-- ============================================================================
-- NEXUS AI - MYSQL 8.0 BASELINE SEED DATABASE (NGƯỜI DÙNG, DỰ ÁN, KỊCH BẢN NỀN)
-- Khong chua django_session, khong chua thong tin ca nhan, tuong thich 100% models.py
-- Huong dan nhap: mysql -u root -p nexus_ai < nexus_ai_seed_mysql.sql
-- ============================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------------------------------------------------------
-- Table & Data: `auth_user`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `auth_user`;
CREATE TABLE `auth_user` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=36 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
INSERT INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (31, 'pbkdf2_sha256$600000$XwRzt2cIXY9Gg911XBlxuP$246GQyD+1Xe+/TdLngjrap+GnH5hIZpftIHm1Hg1CAQ=', '2026-11-24 08:21:14.512', 0, 'admin', 'Võ Lan', 'Anh', 'admin@example.com', 0, 1, '2026-11-11 08:17:34.465');
INSERT INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (32, 'pbkdf2_sha256$600000$wewbE6NTWYwfb8OJJI1IdZ$4xd6cUxOt3l3ylZB/AwyYU9D58Lt/dpJRAGdPAgSsKM=', '2026-11-23 09:13:09.635', 0, 'qalead', 'Trần Minh', 'Quân', 'quan@example.com', 0, 1, '2026-11-11 08:17:34.709');
INSERT INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (33, 'pbkdf2_sha256$600000$BYso2nEhmnhodk9X1Zu9fh$CUQ4eZyJCibgf3gzsNaDltICA0hJxpgYmEwFKuwCYCQ=', '2026-11-23 09:13:08.184', 0, 'qa_engineer', 'Lê Hoàng', 'Nam', 'nam@example.com', 0, 1, '2026-11-11 08:17:34.956');
INSERT INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (34, 'pbkdf2_sha256$600000$fVFTgcp4B6oKPRd66uipEM$7rtyRf4PzW2mj1ID++IGlYHdxEWnYN0ncuGm9jzVAck=', '2026-11-23 09:13:09.698', 0, 'developer', 'Phạm Đức', 'Duy', 'duy@example.com', 0, 1, '2026-11-11 08:17:35.193');
INSERT INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (35, 'pbkdf2_sha256$600000$yExUwdn8PT9FD0vmDhoX6E$lvfvrHkMROqdY7+dotUi+A+tfAWc/0GViMbAzVdAqCc=', '2026-11-23 09:13:09.726', 0, 'viewer', 'Nguyễn Thu', 'Hà', 'ha@example.com', 0, 1, '2026-11-11 08:17:35.428');

-- ----------------------------------------------------------------------------
-- Table & Data: `core_userprofile`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `core_userprofile`;
CREATE TABLE `core_userprofile` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `role` varchar(20) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `user_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `core_userprofile_user_id_5141ad90_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=36 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
INSERT INTO `core_userprofile` (`id`, `role`, `created_at`, `user_id`) VALUES (31, 'admin', '2026-11-11 08:17:34.705', 31);
INSERT INTO `core_userprofile` (`id`, `role`, `created_at`, `user_id`) VALUES (32, 'user', '2026-11-11 08:17:34.952', 32);
INSERT INTO `core_userprofile` (`id`, `role`, `created_at`, `user_id`) VALUES (33, 'user', '2026-11-11 08:17:35.189', 33);
INSERT INTO `core_userprofile` (`id`, `role`, `created_at`, `user_id`) VALUES (34, 'user', '2026-11-11 08:17:35.424', 34);
INSERT INTO `core_userprofile` (`id`, `role`, `created_at`, `user_id`) VALUES (35, 'user', '2026-11-11 08:17:35.660', 35);

-- ----------------------------------------------------------------------------
-- Table & Data: `core_project`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `core_project`;
CREATE TABLE `core_project` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `url` varchar(500) NOT NULL,
  `description` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `owner_id` int(11) DEFAULT NULL,
  `is_deleted` tinyint(1) NOT NULL,
  `test_credentials` longtext NOT NULL,
  `tc_seq_counter` int(10) unsigned NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `core_project_owner_id_26945739_fk_auth_user_id` (`owner_id`),
  CONSTRAINT `core_project_owner_id_26945739_fk_auth_user_id` FOREIGN KEY (`owner_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=39 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
INSERT INTO `core_project` (`id`, `name`, `url`, `description`, `test_credentials`, `is_deleted`, `created_at`, `updated_at`, `owner_id`, `tc_seq_counter`) VALUES (34, 'NexusAI Web Demo Nội Bộ', 'http://web-demo-app.internal', 'Môi trường Web ứng dụng nội bộ thử nghiệm quy trình đăng nhập, biểu mẫu người dùng và phân quyền kiểm thử sandbox.', '', 0, '2026-11-11 08:17:35.666', '2026-11-14 09:31:46.611', 31, 0);
INSERT INTO `core_project` (`id`, `name`, `url`, `description`, `test_credentials`, `is_deleted`, `created_at`, `updated_at`, `owner_id`, `tc_seq_counter`) VALUES (35, 'SauceDemo E-Commerce Core', 'https://www.saucedemo.com', 'Bộ kịch bản kiểm thử E2E tự động hóa luồng Đăng nhập, Duyệt danh mục, Giỏ hàng và Thanh toán trên nền tảng SauceDemo.', 'gAAAAABrBo-25fA8ycNvnSGjcwU6YE3u_T_r-ZAmpz-o_hmU5ZpdgTw7xP4pASlit0_mIsyZIva6gDz8iCNRcUru9LG2SxFMspRyNEcvR1_giRXajOyLObf0AOIzjN6D0nlkLCxBcXKRMNUmcwDy_easxBuncepw1g==', 0, '2026-11-11 08:17:35.670', '2026-11-11 08:17:35.670', 31, 18);
INSERT INTO `core_project` (`id`, `name`, `url`, `description`, `test_credentials`, `is_deleted`, `created_at`, `updated_at`, `owner_id`, `tc_seq_counter`) VALUES (36, 'The Internet Herokuapp', 'https://the-internet.herokuapp.com', 'Hệ thống kiểm thử xác thực và phân quyền The Internet Herokuapp.', '', 0, '2026-11-11 08:17:35.674', '2026-11-13 10:12:01.624', 32, 0);
INSERT INTO `core_project` (`id`, `name`, `url`, `description`, `test_credentials`, `is_deleted`, `created_at`, `updated_at`, `owner_id`, `tc_seq_counter`) VALUES (37, 'DemoQA Automation Practice', 'https://demoqa.com', 'Bộ kiểm thử tự động giao diện và biểu mẫu phức tạp DemoQA.', '', 0, '2026-11-11 08:17:35.677', '2026-11-13 10:12:01.628', 33, 0);
INSERT INTO `core_project` (`id`, `name`, `url`, `description`, `test_credentials`, `is_deleted`, `created_at`, `updated_at`, `owner_id`, `tc_seq_counter`) VALUES (38, 'SauceDemo Mobile Staging (Lưu Trữ Cũ)', 'https://m.saucedemo.com', 'Phiên bản môi trường kiểm thử cũ đã hoàn thành chu kỳ và được chuyển vào Thùng Rác để dọn dẹp không gian dự án.', '', 1, '2026-11-11 08:17:35.682', '2026-11-11 08:17:35.682', 31, 0);

-- ----------------------------------------------------------------------------
-- Table & Data: `core_projectmember`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `core_projectmember`;
CREATE TABLE `core_projectmember` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `role` varchar(20) NOT NULL,
  `joined_at` datetime(6) NOT NULL,
  `project_id` bigint(20) NOT NULL,
  `user_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_projectmember_project_id_user_id_7378f59c_uniq` (`project_id`,`user_id`),
  KEY `core_projectmember_user_id_376cb80f_fk_auth_user_id` (`user_id`),
  CONSTRAINT `core_projectmember_project_id_4190c5a5_fk_core_project_id` FOREIGN KEY (`project_id`) REFERENCES `core_project` (`id`),
  CONSTRAINT `core_projectmember_user_id_376cb80f_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=131 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (111, 'OWNER', '2026-11-11 08:17:35.685', 34, 31);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (112, 'QA_LEAD', '2026-11-11 08:17:35.688', 34, 32);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (113, 'QA_ENGINEER', '2026-11-11 08:17:35.692', 34, 33);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (114, 'DEVELOPER', '2026-11-11 08:17:35.695', 34, 34);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (115, 'VIEWER', '2026-11-11 08:17:35.699', 34, 35);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (116, 'OWNER', '2026-11-11 08:17:35.702', 35, 31);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (117, 'QA_LEAD', '2026-11-11 08:17:35.706', 35, 32);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (118, 'QA_ENGINEER', '2026-11-11 08:17:35.710', 35, 33);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (119, 'DEVELOPER', '2026-11-11 08:17:35.714', 35, 34);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (120, 'VIEWER', '2026-11-11 08:17:35.718', 35, 35);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (121, 'OWNER', '2026-11-11 08:17:35.722', 36, 31);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (122, 'QA_LEAD', '2026-11-11 08:17:35.725', 36, 32);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (123, 'QA_ENGINEER', '2026-11-11 08:17:35.729', 36, 33);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (124, 'DEVELOPER', '2026-11-11 08:17:35.732', 36, 34);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (125, 'VIEWER', '2026-11-11 08:17:35.736', 36, 35);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (126, 'OWNER', '2026-11-11 08:17:35.739', 37, 31);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (127, 'QA_LEAD', '2026-11-11 08:17:35.743', 37, 32);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (128, 'QA_ENGINEER', '2026-11-11 08:17:35.746', 37, 33);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (129, 'DEVELOPER', '2026-11-11 08:17:35.750', 37, 34);
INSERT INTO `core_projectmember` (`id`, `role`, `joined_at`, `project_id`, `user_id`) VALUES (130, 'VIEWER', '2026-11-11 08:17:35.754', 37, 35);

-- ----------------------------------------------------------------------------
-- Table & Data: `core_aigenerationjob`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `core_aigenerationjob`;
CREATE TABLE `core_aigenerationjob` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `target_url` varchar(500) NOT NULL,
  `status` varchar(20) NOT NULL,
  `prompt_tokens` int(11) NOT NULL,
  `completion_tokens` int(11) NOT NULL,
  `total_tokens` int(11) NOT NULL,
  `duration` double NOT NULL,
  `generated_count` int(11) NOT NULL,
  `approved_count` int(11) NOT NULL,
  `rejected_count` int(11) NOT NULL,
  `error_message` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `created_by_id` int(11) DEFAULT NULL,
  `project_id` bigint(20) NOT NULL,
  `scanned_elements_json` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`scanned_elements_json`)),
  `model_name` varchar(50) NOT NULL,
  `cancel_requested` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `core_aigenerationjob_created_by_id_e2dfaddc_fk_auth_user_id` (`created_by_id`),
  KEY `core_aigenerationjob_project_id_865c4d61_fk_core_project_id` (`project_id`),
  CONSTRAINT `core_aigenerationjob_created_by_id_e2dfaddc_fk_auth_user_id` FOREIGN KEY (`created_by_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `core_aigenerationjob_project_id_865c4d61_fk_core_project_id` FOREIGN KEY (`project_id`) REFERENCES `core_project` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- ----------------------------------------------------------------------------
-- Table & Data: `core_testcase`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `core_testcase`;
CREATE TABLE `core_testcase` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `status` varchar(20) NOT NULL,
  `severity` varchar(20) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint(20) DEFAULT NULL,
  `description` longtext NOT NULL,
  `is_ai_generated` tinyint(1) NOT NULL,
  `priority` varchar(10) NOT NULL,
  `generation_job_id` bigint(20) DEFAULT NULL,
  `project_seq` int(10) unsigned NOT NULL DEFAULT 0,
  `code` varchar(20) NOT NULL DEFAULT '',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_testcase_project_seq` (`project_id`,`project_seq`),
  KEY `core_testcase_project_id_37f8a343_fk_core_project_id` (`project_id`),
  KEY `core_testcase_generation_job_id_3d723817_fk_core_aige` (`generation_job_id`),
  CONSTRAINT `core_testcase_generation_job_id_3d723817_fk_core_aige` FOREIGN KEY (`generation_job_id`) REFERENCES `core_aigenerationjob` (`id`),
  CONSTRAINT `core_testcase_project_id_37f8a343_fk_core_project_id` FOREIGN KEY (`project_id`) REFERENCES `core_project` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=169 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (151, 'Đăng nhập thành công với tài khoản tiêu chuẩn', 'CRITICAL', 'P1', 0, 'ACTIVE', '2026-10-28 07:15:24.200', '2026-10-28 07:15:24.200', 35, 'Luồng đăng nhập E2E: Mở trang chủ SauceDemo -> điền tài khoản {{username}} -> điền mật khẩu {{password}} -> bấm nút Login -> kiểm tra chuyển hướng thành công đến /inventory.html', NULL, 1, 'TC-001');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (152, 'Đăng nhập thất bại khi để trống mật khẩu', 'HIGH', 'P1', 0, 'ACTIVE', '2026-10-28 07:15:24.200', '2026-10-28 07:15:24.200', 35, 'Kiểm tra xác thực biên đăng nhập: Điền username hợp lệ nhưng để trống trường password -> bấm Login -> kiểm tra thông báo lỗi hiển thị rõ ràng', NULL, 2, 'TC-002');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (153, 'Đăng nhập thất bại với tài khoản bị khóa locked_out_user', 'CRITICAL', 'P1', 0, 'ACTIVE', '2026-10-28 07:15:24.200', '2026-10-28 07:15:24.200', 35, 'Xác thực hành vi xử lý tài khoản bị khóa: Nhập locked_out_user -> nhập mật khẩu -> bấm Login -> kiểm tra thông báo khóa tài khoản', NULL, 3, 'TC-003');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (154, 'Đăng nhập, thêm sản phẩm Backpack & kiểm tra giỏ hàng', 'CRITICAL', 'P1', 0, 'ACTIVE', '2026-10-28 07:15:24.200', '2026-10-28 07:15:24.200', 35, 'Luồng tương tác mua hàng E2E: Mở SauceDemo -> đăng nhập tài khoản tiêu chuẩn -> bấm thêm Backpack -> nhấp giỏ hàng -> xác nhận sản phẩm đã nằm trong giỏ', NULL, 4, 'TC-004');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (155, 'Đăng nhập, chọn hàng và hoàn tất Checkout đặt hàng thành công', 'CRITICAL', 'P1', 0, 'ACTIVE', '2026-10-28 07:15:24.200', '2026-10-28 07:15:24.200', 35, 'Toàn bộ chu trình mua hàng thương mại điện tử từ đăng nhập, thêm giỏ hàng, điền thông tin người nhận hàng, thanh toán đến màn xác nhận hoàn tất thành công', NULL, 5, 'TC-005');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (156, 'Đăng nhập, Checkout thất bại khi để trống mã bưu chính', 'HIGH', 'P2', 0, 'ACTIVE', '2026-10-28 07:15:24.200', '2026-10-28 07:15:24.200', 35, 'Kiểm thử validation form thông tin thanh toán: Không điền Postal Code và kiểm tra thông báo lỗi \'Error: Postal Code is required\'', NULL, 6, 'TC-006');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (157, 'Đăng nhập và xóa sản phẩm khỏi giỏ hàng từ trang danh mục', 'MEDIUM', 'P2', 0, 'ACTIVE', '2026-10-29 08:40:18.600', '2026-10-29 08:40:18.600', 35, 'Kiểm tra chức năng hủy chọn sản phẩm: Bấm Thêm vào giỏ sau đó bấm nút Xóa ngay tại thẻ sản phẩm danh mục', NULL, 7, 'TC-007');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (158, 'Đăng nhập, thêm nhiều sản phẩm và kiểm tra bộ đếm số lượng giỏ hàng', 'MEDIUM', 'P2', 0, 'ACTIVE', '2026-10-29 08:40:18.600', '2026-10-29 08:40:18.600', 35, 'Thêm liên tiếp 2 sản phẩm khác nhau (Backpack và Bike Light) -> kiểm tra badge số đếm của icon giỏ hàng cập nhật đúng thành 2', NULL, 8, 'TC-008');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (159, 'Sắp xếp danh mục theo giá tăng dần (Price low to high)', 'LOW', 'P3', 0, 'ACTIVE', '2026-10-29 08:40:18.600', '2026-10-29 08:40:18.600', 35, 'Đăng nhập hệ thống -> mở dropdown bộ lọc sắp xếp sản phẩm -> chọn tùy chọn \'Price (low to high)\' -> kiểm tra giá trị option đã được chọn là lohi', NULL, 9, 'TC-009');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (160, 'Sắp xếp danh mục theo giá giảm dần (Price high to low)', 'LOW', 'P3', 0, 'ACTIVE', '2026-10-29 08:40:18.600', '2026-10-29 08:40:18.600', 35, 'Đăng nhập hệ thống -> chọn tùy chọn sắp xếp \'Price (high to low)\' -> kiểm tra giá trị đã chọn là hilo', NULL, 10, 'TC-010');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (161, 'Sắp xếp danh mục theo tên từ Z đến A', 'LOW', 'P3', 0, 'ACTIVE', '2026-10-29 08:40:18.600', '2026-10-29 08:40:18.600', 35, 'Đăng nhập -> kiểm tra bộ lọc tên nghịch đảo: Chọn option \'Name (Z to A)\' và xác thực giá trị đã chọn là za', NULL, 11, 'TC-011');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (162, 'Mở menu trượt điều hướng Sidebar bên trái màn hình', 'LOW', 'P3', 0, 'ACTIVE', '2026-10-29 08:40:18.600', '2026-10-29 08:40:18.600', 35, 'Đăng nhập -> nhấp icon burger menu ở góc trên bên trái -> xác thực sidebar mở ra và nút Logout hiển thị', NULL, 12, 'TC-012');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (163, 'Điều hướng về trang Tất cả sản phẩm All Items từ Sidebar', 'LOW', 'P3', 0, 'ACTIVE', '2026-10-30 09:12:45.400', '2026-10-30 09:12:45.400', 35, 'Đăng nhập -> mở sidebar -> nhấp vào liên kết \'All Items\' -> xác thực vẫn giữ vững tại trang /inventory.html', NULL, 13, 'TC-013');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (164, 'Khôi phục trạng thái ứng dụng Reset App State từ Sidebar', 'LOW', 'P3', 0, 'ACTIVE', '2026-10-30 09:12:45.400', '2026-10-30 09:12:45.400', 35, 'Đăng nhập -> mở menu điều hướng -> nhấp nút Reset App State để đưa giỏ hàng và danh mục về mặc định ban đầu', NULL, 14, 'TC-014');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (165, 'Xem chi tiết thông tin sản phẩm Sauce Labs Fleece Jacket', 'MEDIUM', 'P2', 0, 'ACTIVE', '2026-10-30 09:12:45.400', '2026-10-30 09:12:45.400', 35, 'Đăng nhập -> nhấp vào tiêu đề sản phẩm Sauce Labs Fleece Jacket -> kiểm tra chuyển hướng đến trang chi tiết /inventory-item.html?id=5 và giá hiển thị $49.99', NULL, 15, 'TC-015');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (166, 'Quay lại danh mục sản phẩm bằng nút Back to products', 'MEDIUM', 'P2', 0, 'ACTIVE', '2026-10-30 09:12:45.400', '2026-10-30 09:12:45.400', 35, 'Đăng nhập -> vào trang chi tiết sản phẩm -> nhấp nút Back to products -> xác thực hệ thống điều hướng quay trở lại trang danh mục /inventory.html', NULL, 16, 'TC-016');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (167, 'Đăng xuất khỏi hệ thống từ thanh điều hướng Logout', 'HIGH', 'P1', 0, 'ACTIVE', '2026-10-30 09:12:45.400', '2026-10-30 09:12:45.400', 35, 'Đăng nhập -> mở Sidebar -> nhấp Logout -> kiểm tra phiên làm việc kết thúc và quay lại trang chủ đăng nhập https://www.saucedemo.com/', NULL, 17, 'TC-017');
INSERT INTO `core_testcase` (`id`, `name`, `severity`, `priority`, `is_ai_generated`, `status`, `created_at`, `updated_at`, `project_id`, `description`, `generation_job_id`, `project_seq`, `code`) VALUES (168, 'Chặn truy cập trực tiếp vào inventory khi chưa đăng nhập', 'HIGH', 'P1', 0, 'ACTIVE', '2026-10-30 09:12:45.400', '2026-10-30 09:12:45.400', 35, 'Kiểm tra bảo mật phân quyền URL: Mở trực tiếp /inventory.html khi chưa có phiên đăng nhập -> xác thực hệ thống chặn và hiện lỗi Epic sadface', NULL, 18, 'TC-018');

-- ----------------------------------------------------------------------------
-- Table & Data: `core_teststep`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `core_teststep`;
CREATE TABLE `core_teststep` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `step_order` int(10) unsigned NOT NULL CHECK (`step_order` >= 0),
  `action_type` varchar(30) NOT NULL,
  `target_selector` varchar(500) NOT NULL,
  `input_value` varchar(500) NOT NULL,
  `assertion_type` varchar(30) NOT NULL,
  `expected_value` varchar(500) NOT NULL,
  `description` varchar(500) NOT NULL,
  `test_case_id` bigint(20) NOT NULL,
  `expected_error_message` varchar(500) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `core_teststep_test_case_id_143b9b00_fk_core_testcase_id` (`test_case_id`),
  CONSTRAINT `core_teststep_test_case_id_143b9b00_fk_core_testcase_id` FOREIGN KEY (`test_case_id`) REFERENCES `core_testcase` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=598 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (470, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Điều hướng đến trang đăng nhập SauceDemo', 151);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (471, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản tiêu chuẩn vào ô username', 151);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (472, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu kiểm thử bảo mật', 151);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (473, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Nhấp nút Login và xác thực URL đích chứa /inventory.html', 151);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (474, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập', 152);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (475, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 152);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (476, 3, 'click', '[data-test="login-button"]', '', 'assert_text_contains', 'Epic sadface: Password is required', '', 'Bấm Login và kiểm tra thông báo lỗi yêu cầu password', 152);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (477, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập', 153);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (478, 2, 'fill', '[data-test="username"]', 'locked_out_user', 'assert_visible', '', '', 'Nhập tên tài khoản bị khóa', 153);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (479, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 153);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (480, 4, 'click', '[data-test="login-button"]', '', 'assert_text_contains', 'Epic sadface: Sorry, this user has been locked out.', '', 'Kiểm tra thông báo tài khoản bị khóa', 153);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (481, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập SauceDemo', 154);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (482, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản tiêu chuẩn', 154);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (483, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu kiểm thử', 154);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (484, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Bấm đăng nhập', 154);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (485, 5, 'click', '[data-test="add-to-cart-sauce-labs-backpack"]', '', 'assert_text_equals', 'Remove', '', 'Thêm Sauce Labs Backpack vào giỏ hàng', 154);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (486, 6, 'click', '.shopping_cart_link', '', 'assert_url_contains', '/cart.html', '', 'Điều hướng vào trang giỏ hàng', 154);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (487, 7, 'wait_for_selector', '.cart_item', '', 'assert_text_contains', 'Sauce Labs Backpack', '', 'Xác nhận sản phẩm đã có mặt trong giỏ hàng', 154);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (488, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Khởi tạo luồng mua hàng', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (489, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (490, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (491, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập hệ thống', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (492, 5, 'click', '[data-test="add-to-cart-sauce-labs-backpack"]', '', 'assert_text_equals', 'Remove', '', 'Thêm sản phẩm', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (493, 6, 'click', '.shopping_cart_link', '', 'assert_url_contains', '/cart.html', '', 'Mở giỏ hàng', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (494, 7, 'click', '[data-test="checkout"]', '', 'assert_url_contains', '/checkout-step-one.html', '', 'Tiến hành Checkout', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (495, 8, 'fill', '[data-test="firstName"]', 'John', 'assert_visible', '', '', 'Điền Tên người nhận', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (496, 9, 'fill', '[data-test="lastName"]', 'Doe', 'assert_visible', '', '', 'Điền Họ người nhận', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (497, 10, 'fill', '[data-test="postalCode"]', '70000', 'assert_visible', '', '', 'Điền Mã bưu chính', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (498, 11, 'click', '[data-test="continue"]', '', 'assert_url_contains', '/checkout-step-two.html', '', 'Bấm Continue sang xác nhận đơn', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (499, 12, 'click', '[data-test="finish"]', '', 'assert_text_contains', 'Thank you for your order!', '', 'Hoàn tất đơn hàng', 155);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (500, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang chủ', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (501, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập user', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (502, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập password', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (503, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (504, 5, 'click', '[data-test="add-to-cart-sauce-labs-backpack"]', '', 'assert_text_equals', 'Remove', '', 'Thêm sản phẩm', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (505, 6, 'click', '.shopping_cart_link', '', 'assert_url_contains', '/cart.html', '', 'Mở giỏ hàng', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (506, 7, 'click', '[data-test="checkout"]', '', 'assert_url_contains', '/checkout-step-one.html', '', 'Bấm Checkout', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (507, 8, 'fill', '[data-test="firstName"]', 'John', 'assert_visible', '', '', 'Điền Tên', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (508, 9, 'fill', '[data-test="lastName"]', 'Doe', 'assert_visible', '', '', 'Điền Họ', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (509, 10, 'click', '[data-test="continue"]', '', 'assert_text_contains', 'Error: Postal Code is required', '', 'Kiểm tra thông báo lỗi thiếu Postal Code', 156);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (510, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập', 157);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (511, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập user', 157);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (512, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 157);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (513, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 157);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (514, 5, 'click', '[data-test="add-to-cart-sauce-labs-backpack"]', '', 'assert_text_equals', 'Remove', '', 'Thêm sản phẩm', 157);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (515, 6, 'click', '[data-test="remove-sauce-labs-backpack"]', '', 'assert_text_equals', 'Add to cart', '', 'Xóa sản phẩm và nút chuyển lại Add to cart', 157);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (516, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập', 158);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (517, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 158);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (518, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 158);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (519, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập hệ thống', 158);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (520, 5, 'click', '[data-test="add-to-cart-sauce-labs-backpack"]', '', 'assert_visible', '', '', 'Thêm sản phẩm 1', 158);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (521, 6, 'click', '[data-test="add-to-cart-sauce-labs-bike-light"]', '', 'assert_text_contains', '2', '', 'Thêm sản phẩm 2 và kiểm tra số đếm badge giỏ hàng', 158);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (522, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập SauceDemo', 159);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (523, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản tiêu chuẩn', 159);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (524, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu kiểm thử', 159);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (525, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập vào trang danh mục sản phẩm', 159);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (526, 5, 'select_option', '[data-test="product-sort-container"]', 'lohi', 'assert_value_equals', 'lohi', '', 'Chọn bộ lọc sắp xếp giá tăng dần', 159);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (527, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang chủ', 160);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (528, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 160);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (529, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 160);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (530, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 160);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (531, 5, 'select_option', '[data-test="product-sort-container"]', 'hilo', 'assert_value_equals', 'hilo', '', 'Chọn sắp xếp giá giảm dần', 160);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (532, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang SauceDemo', 161);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (533, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập username', 161);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (534, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập password', 161);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (535, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 161);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (536, 5, 'select_option', '[data-test="product-sort-container"]', 'za', 'assert_value_equals', 'za', '', 'Chọn sắp xếp tên Z đến A', 161);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (537, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập', 162);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (538, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 162);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (539, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 162);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (540, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 162);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (541, 5, 'click', '#react-burger-menu-btn', '', 'assert_visible', '', '', 'Nhấp mở burger menu', 162);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (542, 6, 'wait_for_selector', '#logout_sidebar_link', '', 'assert_text_contains', 'Logout', '', 'Kiểm tra nút Logout xuất hiện trong menu', 162);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (543, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập', 163);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (544, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 163);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (545, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 163);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (546, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 163);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (547, 5, 'click', '#react-burger-menu-btn', '', 'assert_visible', '', '', 'Mở sidebar', 163);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (548, 6, 'click', '#inventory_sidebar_link', '', 'assert_url_contains', '/inventory.html', '', 'Nhấp All Items và kiểm tra URL', 163);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (549, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập', 164);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (550, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 164);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (551, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 164);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (552, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 164);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (553, 5, 'click', '#react-burger-menu-btn', '', 'assert_visible', '', '', 'Mở sidebar', 164);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (554, 6, 'click', '#reset_sidebar_link', '', 'assert_visible', '', '', 'Nhấp nút Reset App State', 164);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (555, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang SauceDemo', 165);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (556, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 165);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (557, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 165);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (558, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 165);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (559, 5, 'click', '#item_5_title_link', '', 'assert_url_contains', '/inventory-item.html?id=5', '', 'Nhấp xem chi tiết áo Fleece Jacket', 165);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (560, 6, 'wait_for_selector', '.inventory_details_price', '', 'assert_text_contains', '$49.99', '', 'Xác nhận giá tiền sản phẩm là $49.99', 165);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (561, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang SauceDemo', 166);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (562, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 166);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (563, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 166);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (564, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 166);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (565, 5, 'click', '#item_5_title_link', '', 'assert_url_contains', '/inventory-item.html?id=5', '', 'Xem chi tiết', 166);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (566, 6, 'click', '[data-test="back-to-products"]', '', 'assert_url_contains', '/inventory.html', '', 'Nhấp nút quay lại danh mục', 166);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (567, 1, 'navigate', 'https://www.saucedemo.com', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Mở trang đăng nhập', 167);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (568, 2, 'fill', '[data-test="username"]', '{{username}}', 'assert_visible', '', '', 'Nhập tài khoản', 167);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (569, 3, 'fill', '[data-test="password"]', '{{password}}', 'assert_visible', '', '', 'Nhập mật khẩu', 167);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (570, 4, 'click', '[data-test="login-button"]', '', 'assert_url_contains', '/inventory.html', '', 'Đăng nhập', 167);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (571, 5, 'click', '#react-burger-menu-btn', '', 'assert_visible', '', '', 'Mở thanh điều hướng sidebar', 167);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (572, 6, 'click', '#logout_sidebar_link', '', 'assert_url_equals', 'https://www.saucedemo.com/', '', 'Bấm Logout và xác thực điều hướng về trang chủ', 167);
INSERT INTO `core_teststep` (`id`, `step_order`, `action_type`, `target_selector`, `input_value`, `assertion_type`, `expected_value`, `expected_error_message`, `description`, `test_case_id`) VALUES (573, 1, 'navigate', 'https://www.saucedemo.com/inventory.html', '', 'assert_text_contains', 'Epic sadface: You can only access \'/inventory.html\' when you are logged in.', '', 'Cố gắng truy cập trái phép vào trang inventory', 168);

-- ----------------------------------------------------------------------------
-- Table & Data: `core_testrun`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `core_testrun`;
CREATE TABLE `core_testrun` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `run_code` varchar(64) NOT NULL,
  `trigger_type` varchar(20) NOT NULL,
  `status` varchar(20) NOT NULL,
  `total_tests` int(11) NOT NULL,
  `passed_tests` int(11) NOT NULL,
  `failed_tests` int(11) NOT NULL,
  `error_tests` int(11) NOT NULL,
  `duration` double NOT NULL,
  `started_at` datetime(6) DEFAULT NULL,
  `completed_at` datetime(6) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `project_id` bigint(20) NOT NULL,
  `triggered_by_id` int(11) DEFAULT NULL,
  `cancel_requested` tinyint(1) NOT NULL,
  `current_step_text` varchar(255) NOT NULL,
  `logs_json` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`logs_json`)),
  `progress_percent` int(11) NOT NULL,
  `running_tests` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `run_code` (`run_code`),
  KEY `core_testrun_project_id_31400957_fk_core_project_id` (`project_id`),
  KEY `core_testrun_triggered_by_id_ab0a0a96_fk_auth_user_id` (`triggered_by_id`),
  CONSTRAINT `core_testrun_project_id_31400957_fk_core_project_id` FOREIGN KEY (`project_id`) REFERENCES `core_project` (`id`),
  CONSTRAINT `core_testrun_triggered_by_id_ab0a0a96_fk_auth_user_id` FOREIGN KEY (`triggered_by_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- ----------------------------------------------------------------------------
-- Table & Data: `core_testresult`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `core_testresult`;
CREATE TABLE `core_testresult` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `status` varchar(20) NOT NULL,
  `duration` double NOT NULL,
  `error_message` longtext NOT NULL,
  `failed_step_number` int(11) DEFAULT NULL,
  `screenshot_path` varchar(500) NOT NULL,
  `trace_path` varchar(500) NOT NULL,
  `step_results_log` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`step_results_log`)),
  `executed_at` datetime(6) NOT NULL,
  `test_case_id` bigint(20) DEFAULT NULL,
  `test_run_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `core_testresult_test_case_id_06149cbc_fk_core_testcase_id` (`test_case_id`),
  KEY `core_testresult_test_run_id_3bc3545e_fk_core_testrun_id` (`test_run_id`),
  CONSTRAINT `core_testresult_test_case_id_06149cbc_fk_core_testcase_id` FOREIGN KEY (`test_case_id`) REFERENCES `core_testcase` (`id`),
  CONSTRAINT `core_testresult_test_run_id_3bc3545e_fk_core_testrun_id` FOREIGN KEY (`test_run_id`) REFERENCES `core_testrun` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- ----------------------------------------------------------------------------
-- Table & Data: `core_aievaluationlog`
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `core_aievaluationlog`;
CREATE TABLE `core_aievaluationlog` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `schema_valid` tinyint(1) NOT NULL,
  `dom_grounded` tinyint(1) NOT NULL,
  `assertion_valid` tinyint(1) NOT NULL,
  `quality_score` double NOT NULL,
  `validation_details` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`validation_details`)),
  `review_status` varchar(20) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `reviewer_id` int(11) DEFAULT NULL,
  `test_case_id` bigint(20) NOT NULL,
  `dry_run_status` varchar(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `core_aievaluationlog_reviewer_id_60218276_fk_auth_user_id` (`reviewer_id`),
  KEY `core_aievaluationlog_test_case_id_b8e5d96c_fk_core_testcase_id` (`test_case_id`),
  CONSTRAINT `core_aievaluationlog_reviewer_id_60218276_fk_auth_user_id` FOREIGN KEY (`reviewer_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `core_aievaluationlog_test_case_id_b8e5d96c_fk_core_testcase_id` FOREIGN KEY (`test_case_id`) REFERENCES `core_testcase` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

SET FOREIGN_KEY_CHECKS = 1;
