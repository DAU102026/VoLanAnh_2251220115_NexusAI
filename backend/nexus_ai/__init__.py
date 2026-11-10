from django.db.backends.base.base import BaseDatabaseWrapper
from django.db.backends.mysql.features import DatabaseFeatures

# Bỏ qua kiểm tra phiên bản tối thiểu để tương thích với MariaDB 10.4 của XAMPP
BaseDatabaseWrapper.check_database_version_supported = lambda self: None
DatabaseFeatures.can_return_columns_from_insert = False


