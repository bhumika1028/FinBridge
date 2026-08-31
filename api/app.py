from __future__ import annotations
import os
import django
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

# Initialize Django ORM for FastAPI usage
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'finapps.settings')
django.setup()

from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.middleware.cors import CORSMiddleware
from django.conf import settings
from django.contrib.auth.models import User
from apps.accounts.models import APIToken, Profile
from apps.banking.models import BankConnection
from apps.insights.ml_engine import compute_insights
from apps.agents.services import (
    health_agent_reply,
    loan_agent_reply,
    invest_agent_reply,
    get_invest_products,
    get_health_catalog
)

fastapi_app = FastAPI(
    title="FinBridge AI Financial Intelligence API",
    description="Production-grade AI Advisory and Volatility Analytics REST API for Gig Economy & Informal Workers in India.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- PYDANTIC SCHEMAS ---

class HealthResponse(BaseModel):
    ok: bool
    service: str = "FinBridge Gig Intelligence Engine"
    version: str = "1.0.0"


class InsightsResponse(BaseModel):
    data: Dict[str, Any]


class VolatilityResponse(BaseModel):
    volatility_index: float = Field(..., description="0-100 volatility index")
    runway_months: float = Field(..., description="Survival runway in months")
    runway_days: int = Field(..., description="Survival runway in days")
    daily_micro_sip: float = Field(..., description="Suggested daily SIP amount in INR")
    weekly_micro_sip: float = Field(..., description="Suggested weekly SIP amount in INR")
    credit_grade: str


class AgentPromptRequest(BaseModel):
    prompt: str = Field(..., min_length=2, example="Recommend a family floater plan for 2 adults and 1 kid")


class AgentReplyResponse(BaseModel):
    agent: str
    reply: str
    context_risk_score: Optional[float] = None


# --- AUTH DEPENDENCY ---

def get_current_user(authorization: Optional[str] = Header(default=None)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed Authorization header. Expected: Bearer <API_TOKEN>"
        )
    token_value = authorization.split(" ", 1)[1].strip()
    try:
        token_obj = APIToken.objects.select_related('user').get(token=token_value)
    except APIToken.DoesNotExist:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired API token")
    return token_obj.user


def _resolve_user_insights(user: User) -> Dict[str, Any]:
    profile = Profile.objects.filter(user=user).first()
    income = float(profile.monthly_income) if profile and profile.monthly_income else 35000.0
    bank = BankConnection.objects.filter(user=user).first()

    source = None
    if bank:
        source = bank.get_source()
    if not source:
        sample_path = settings.BASE_DIR / 'samples' / 'gig_worker_statement_sample.csv'
        source = str(sample_path) if sample_path.exists() else None

    if not source:
        raise HTTPException(status_code=400, detail="No bank statement or demo source connected for user.")

    return compute_insights(source, monthly_income=income)


# --- REST ENDPOINTS ---

@fastapi_app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check():
    return HealthResponse(ok=True)


@fastapi_app.get("/insights", response_model=InsightsResponse, tags=["Financial Analytics"])
def get_insights(user: User = Depends(get_current_user)):
    """Computes comprehensive financial insights from linked statement."""
    try:
        insights = _resolve_user_insights(user)
        return {"data": insights}
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Analytics computation failed: {str(e)}")


@fastapi_app.get("/insights/volatility", response_model=VolatilityResponse, tags=["Financial Analytics"])
def get_volatility(user: User = Depends(get_current_user)):
    """Fetches high-level volatility index and cash-flow runway metrics."""
    try:
        insights = _resolve_user_insights(user)
        return VolatilityResponse(
            volatility_index=insights.get('volatility_index', 0.0),
            runway_months=insights.get('runway_months', 0.0),
            runway_days=insights.get('runway_days', 0),
            daily_micro_sip=insights.get('daily_micro_sip', 50.0),
            weekly_micro_sip=insights.get('weekly_micro_sip', 350.0),
            credit_grade=insights.get('credit_grade', 'B')
        )
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Volatility computation error: {str(e)}")


@fastapi_app.post("/agents/health", response_model=AgentReplyResponse, tags=["AI Agents"])
def ask_health_agent(req: AgentPromptRequest, user: User = Depends(get_current_user)):
    """Queries the Health Insurance AI Agent with personalized financial context."""
    insights = _resolve_user_insights(user)
    reply = health_agent_reply(insights, req.prompt)
    return AgentReplyResponse(agent="Health & Micro-Insurance", reply=reply, context_risk_score=insights.get('risk_score'))


@fastapi_app.post("/agents/invest", response_model=AgentReplyResponse, tags=["AI Agents"])
def ask_invest_agent(req: AgentPromptRequest, user: User = Depends(get_current_user)):
    """Queries the Investment & Micro-SIP AI Agent."""
    insights = _resolve_user_insights(user)
    reply = invest_agent_reply(insights, req.prompt)
    return AgentReplyResponse(agent="Investment & Micro-SIP", reply=reply, context_risk_score=insights.get('risk_score'))


@fastapi_app.post("/agents/loan", response_model=AgentReplyResponse, tags=["AI Agents"])
def ask_loan_agent(req: AgentPromptRequest, user: User = Depends(get_current_user)):
    """Queries the Loan & NBFC Eligibility AI Agent."""
    insights = _resolve_user_insights(user)
    reply = loan_agent_reply(insights, req.prompt)
    return AgentReplyResponse(agent="Loan & NBFC Eligibility", reply=reply, context_risk_score=insights.get('risk_score'))


@fastapi_app.get("/demo/sample-data", tags=["Recruiter Sandbox"])
def get_sample_sandbox_data():
    """Unauthenticated public sandbox endpoint providing sample analytics for portfolio recruiters."""
    sample_path = settings.BASE_DIR / 'samples' / 'gig_worker_statement_sample.csv'
    if not sample_path.exists():
        raise HTTPException(status_code=404, detail="Sample dataset not found.")
    insights = compute_insights(str(sample_path), monthly_income=38000.0)
    return {
        "persona": "Rahul (Zomato & Swiggy Delivery Partner, Bengaluru)",
        "sample_analytics": insights
    }
