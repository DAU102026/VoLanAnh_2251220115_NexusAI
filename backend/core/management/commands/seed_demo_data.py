from pathlib import Path
from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.contrib.auth.models import User
from django.utils import timezone
from core.models import UserProfile, Project, ProjectMember, TestCase


class Command(BaseCommand):
    help = "Nạp dữ liệu mẫu NexusAI một lần (idempotent) cho TiDB Cloud Starter (MySQL 8.0)."

    def handle(self, *args, **options):
        if User.objects.exists():
            self.stdout.write(self.style.SUCCESS("CSDL đã có dữ liệu người dùng, bỏ qua bước seed."))
            return

        fixture_path = Path(__file__).resolve().parents[2] / 'fixtures' / 'demo_seed.json'
        if not fixture_path.exists():
            self.stdout.write(self.style.WARNING(f"Không tìm thấy fixture tại {fixture_path}"))
            return

        call_command('loaddata', str(fixture_path), verbosity=1)
        now = timezone.now()
        User.objects.update(date_joined=now, last_login=None)
        UserProfile.objects.update(created_at=now)
        Project.objects.update(created_at=now, updated_at=now)
        ProjectMember.objects.update(joined_at=now)
        TestCase.objects.update(created_at=now, updated_at=now)
        self.stdout.write(self.style.SUCCESS("Đã nạp thành công dữ liệu mẫu NexusAI từ demo_seed.json!"))
