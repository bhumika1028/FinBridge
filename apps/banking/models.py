import os
from django.db import models
from django.contrib.auth.models import User


class BankConnection(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bank_connections')
    bank_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)
    ifsc_code = models.CharField(max_length=20)
    csv_url = models.URLField(blank=True, max_length=500)
    statement_file = models.FileField(upload_to='statements/', blank=True, null=True)
    is_demo = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        demo_tag = " (Demo)" if self.is_demo else ""
        return f"{self.user.username} - {self.bank_name}{demo_tag}"

    def get_source(self):
        """Returns statement file path if exists, otherwise CSV URL."""
        if self.statement_file and hasattr(self.statement_file, 'path') and os.path.exists(self.statement_file.path):
            return self.statement_file.path
        if self.csv_url:
            return self.csv_url
        return None
