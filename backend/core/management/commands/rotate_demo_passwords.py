import os
import secrets
import string

from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

DEMO_USERNAMES = ['admin', 'qalead', 'qa_engineer', 'developer', 'viewer']


def generate_strong_password(length=16):
    """Sinh mật khẩu ngẫu nhiên mạnh (chữ hoa, chữ thường, số, ký tự đặc biệt)."""
    alphabet = string.ascii_letters + string.digits + '!@#$%^&*-_'
    while True:
        pwd = ''.join(secrets.choice(alphabet) for _ in range(length))
        if (any(c.islower() for c in pwd) and any(c.isupper() for c in pwd)
                and any(c.isdigit() for c in pwd) and any(c in '!@#$%^&*-_' for c in pwd)):
            return pwd


class Command(BaseCommand):
    help = (
        "Đổi mật khẩu 5 tài khoản demo dùng chung sau buổi chấm (admin, qalead, qa_engineer, developer, viewer). "
        "Mặc định sinh mật khẩu ngẫu nhiên mạnh riêng cho từng tài khoản và đăng xuất mọi phiên đang mở của họ."
    )

    def add_arguments(self, parser):
        parser.add_argument('--users', nargs='+', default=None,
                            help='Danh sách username cần đổi (mặc định 5 tài khoản demo).')
        parser.add_argument('--password', default=None,
                            help='Dùng một mật khẩu cố định cho tất cả (không khuyến nghị). '
                                 'Có thể đặt qua biến môi trường DEMO_PASSWORD.')
        parser.add_argument('--length', type=int, default=16, help='Độ dài mật khẩu ngẫu nhiên (mặc định 16).')
        parser.add_argument('--deactivate', action='store_true',
                            help='Khóa (is_active=False) các tài khoản demo thay vì chỉ đổi mật khẩu.')

    def handle(self, *args, **options):
        usernames = options['users'] or DEMO_USERNAMES
        fixed_pwd = options['password'] or os.getenv('DEMO_PASSWORD', '').strip() or None
        if fixed_pwd and len(fixed_pwd) < 12:
            raise CommandError('Mật khẩu cố định phải dài tối thiểu 12 ký tự.')
        if options['length'] < 12:
            raise CommandError('--length tối thiểu là 12.')

        users = list(User.objects.filter(username__in=usernames))
        missing = sorted(set(usernames) - {u.username for u in users})
        if missing:
            self.stdout.write(self.style.WARNING(f"Bỏ qua tài khoản không tồn tại: {', '.join(missing)}"))
        if not users:
            raise CommandError('Không tìm thấy tài khoản demo nào để đổi mật khẩu.')

        user_ids = {str(u.pk) for u in users}
        results = []
        for u in users:
            new_pwd = fixed_pwd or generate_strong_password(options['length'])
            u.set_password(new_pwd)
            update_fields = ['password']
            if options['deactivate']:
                u.is_active = False
                update_fields.append('is_active')
            u.save(update_fields=update_fields)
            results.append((u.username, new_pwd))

        # Đăng xuất toàn bộ phiên đang mở của các tài khoản vừa đổi mật khẩu
        killed = 0
        for sess in Session.objects.filter(expire_date__gt=timezone.now()):
            try:
                if str(sess.get_decoded().get('_auth_user_id')) in user_ids:
                    sess.delete()
                    killed += 1
            except Exception:
                continue

        self.stdout.write(self.style.SUCCESS(f"Đã đổi mật khẩu {len(results)} tài khoản demo, hủy {killed} phiên đăng nhập."))
        self.stdout.write("Lưu mật khẩu mới ở nơi an toàn, KHÔNG ghi lại vào tài liệu công khai:")
        for username, pwd in results:
            self.stdout.write(f"  {username:<14} {pwd}")
        if options['deactivate']:
            self.stdout.write(self.style.WARNING('Các tài khoản trên đã bị khóa (is_active=False).'))
