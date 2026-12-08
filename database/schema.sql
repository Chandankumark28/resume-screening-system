-- MySQL schema generated from the Django migrations (scripts/export_schema_sql.py).
-- Application tables only; Django's auth/admin/session/token-blacklist tables are created by `manage.py migrate`.
-- Prefer `python manage.py migrate` for real deployments.

CREATE DATABASE IF NOT EXISTS resume_screening CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE resume_screening;
SET FOREIGN_KEY_CHECKS = 0;

-- ---- authentication.0001_initial ----
--
-- Create model User
--
CREATE TABLE `users` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `password` varchar(128) NOT NULL, `last_login` datetime(6) NULL, `is_superuser` bool NOT NULL, `first_name` varchar(150) NOT NULL, `last_name` varchar(150) NOT NULL, `is_staff` bool NOT NULL, `is_active` bool NOT NULL, `date_joined` datetime(6) NOT NULL, `email` varchar(254) NOT NULL UNIQUE, `role` varchar(20) NOT NULL, `created_at` datetime(6) NOT NULL, `updated_at` datetime(6) NOT NULL);
CREATE TABLE `users_groups` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `user_id` bigint NOT NULL, `group_id` integer NOT NULL);
CREATE TABLE `users_user_permissions` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `user_id` bigint NOT NULL, `permission_id` integer NOT NULL);
CREATE INDEX `users_role_f0571928` ON `users` (`role`);
ALTER TABLE `users_groups` ADD CONSTRAINT `users_groups_user_id_group_id_fc7788e8_uniq` UNIQUE (`user_id`, `group_id`);
ALTER TABLE `users_groups` ADD CONSTRAINT `users_groups_user_id_f500bee5_fk_users_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`);
ALTER TABLE `users_groups` ADD CONSTRAINT `users_groups_group_id_2f3517aa_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`);
ALTER TABLE `users_user_permissions` ADD CONSTRAINT `users_user_permissions_user_id_permission_id_3b86cbdf_uniq` UNIQUE (`user_id`, `permission_id`);
ALTER TABLE `users_user_permissions` ADD CONSTRAINT `users_user_permissions_user_id_92473840_fk_users_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`);
ALTER TABLE `users_user_permissions` ADD CONSTRAINT `users_user_permissio_permission_id_6d08dcd2_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`);

-- ---- recruiters.0001_initial ----
--
-- Create model RecruiterProfile
--
CREATE TABLE `recruiter_profiles` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `full_name` varchar(150) NOT NULL, `company_name` varchar(200) NOT NULL, `company_website` varchar(200) NOT NULL, `designation` varchar(120) NOT NULL, `phone` varchar(30) NOT NULL, `created_at` datetime(6) NOT NULL, `updated_at` datetime(6) NOT NULL, `user_id` bigint NOT NULL UNIQUE);
ALTER TABLE `recruiter_profiles` ADD CONSTRAINT `recruiter_profiles_user_id_5f07b419_fk_users_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`);

-- ---- jobs.0001_initial ----
--
-- Create model Skill
--
CREATE TABLE `skills` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `name` varchar(100) NOT NULL UNIQUE, `domain` varchar(30) NOT NULL);
--
-- Create model Job
--
CREATE TABLE `jobs` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `title` varchar(200) NOT NULL, `company` varchar(200) NOT NULL, `description` longtext NOT NULL, `category` varchar(60) NOT NULL, `location` varchar(120) NOT NULL, `employment_type` varchar(20) NOT NULL, `min_experience` numeric(4, 1) NOT NULL, `salary_min` integer UNSIGNED NULL CHECK (`salary_min` >= 0), `salary_max` integer UNSIGNED NULL CHECK (`salary_max` >= 0), `is_active` bool NOT NULL, `created_at` datetime(6) NOT NULL, `updated_at` datetime(6) NOT NULL, `recruiter_id` bigint NOT NULL);
--
-- Create model JobSkill
--
CREATE TABLE `job_skills` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `importance` varchar(10) NOT NULL, `job_id` bigint NOT NULL, `skill_id` bigint NOT NULL);
--
-- Add field skills to job
--
-- (no-op)
--
-- Create constraint uniq_job_skill on model jobskill
--
ALTER TABLE `job_skills` ADD CONSTRAINT `uniq_job_skill` UNIQUE (`job_id`, `skill_id`);
--
-- Create index idx_jobs_category on field(s) category of model job
--
CREATE INDEX `idx_jobs_category` ON `jobs` (`category`);
--
-- Create index idx_jobs_active_created on field(s) is_active, created_at of model job
--
CREATE INDEX `idx_jobs_active_created` ON `jobs` (`is_active`, `created_at`);
--
-- Create index idx_jobs_location on field(s) location of model job
--
CREATE INDEX `idx_jobs_location` ON `jobs` (`location`);
CREATE INDEX `skills_domain_1e683cd0` ON `skills` (`domain`);
ALTER TABLE `jobs` ADD CONSTRAINT `jobs_recruiter_id_d850c0f7_fk_recruiter_profiles_id` FOREIGN KEY (`recruiter_id`) REFERENCES `recruiter_profiles` (`id`);
ALTER TABLE `job_skills` ADD CONSTRAINT `job_skills_job_id_680b1a54_fk_jobs_id` FOREIGN KEY (`job_id`) REFERENCES `jobs` (`id`);
ALTER TABLE `job_skills` ADD CONSTRAINT `job_skills_skill_id_2e20aa5e_fk_skills_id` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`);

-- ---- candidates.0001_initial ----
--
-- Create model CandidateProfile
--
CREATE TABLE `candidate_profiles` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `full_name` varchar(150) NOT NULL, `phone` varchar(30) NOT NULL, `location` varchar(120) NOT NULL, `headline` varchar(200) NOT NULL, `summary` longtext NOT NULL, `years_experience` numeric(4, 1) NOT NULL, `education_level` varchar(20) NOT NULL, `predicted_category` varchar(60) NOT NULL, `readiness_score` double precision NULL, `cluster_name` varchar(120) NOT NULL, `is_synthetic` bool NOT NULL, `created_at` datetime(6) NOT NULL, `updated_at` datetime(6) NOT NULL, `user_id` bigint NOT NULL UNIQUE);
--
-- Create model CandidateSkill
--
CREATE TABLE `candidate_skills` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `source` varchar(10) NOT NULL, `created_at` datetime(6) NOT NULL, `candidate_id` bigint NOT NULL, `skill_id` bigint NOT NULL);
--
-- Add field skills to candidateprofile
--
-- (no-op)
--
-- Create constraint uniq_candidate_skill on model candidateskill
--
ALTER TABLE `candidate_skills` ADD CONSTRAINT `uniq_candidate_skill` UNIQUE (`candidate_id`, `skill_id`);
--
-- Create index idx_cand_experience on field(s) years_experience of model candidateprofile
--
CREATE INDEX `idx_cand_experience` ON `candidate_profiles` (`years_experience`);
ALTER TABLE `candidate_profiles` ADD CONSTRAINT `candidate_profiles_user_id_08703c01_fk_users_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`);
CREATE INDEX `candidate_profiles_predicted_category_0aa663d9` ON `candidate_profiles` (`predicted_category`);
ALTER TABLE `candidate_skills` ADD CONSTRAINT `candidate_skills_candidate_id_8c9e58c7_fk_candidate_profiles_id` FOREIGN KEY (`candidate_id`) REFERENCES `candidate_profiles` (`id`);
ALTER TABLE `candidate_skills` ADD CONSTRAINT `candidate_skills_skill_id_de36e076_fk_skills_id` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`);

-- ---- resumes.0001_initial ----
--
-- Create model Resume
--
CREATE TABLE `resumes` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `file` varchar(100) NOT NULL, `original_filename` varchar(255) NOT NULL, `file_type` varchar(10) NOT NULL, `file_size` integer UNSIGNED NOT NULL CHECK (`file_size` >= 0), `status` varchar(10) NOT NULL, `extracted_text` longtext NOT NULL, `cleaned_text` longtext NOT NULL, `education` json NOT NULL, `experience` json NOT NULL, `analysis` json NOT NULL, `error_message` longtext NOT NULL, `uploaded_at` datetime(6) NOT NULL, `processed_at` datetime(6) NULL, `candidate_id` bigint NOT NULL);
ALTER TABLE `resumes` ADD CONSTRAINT `resumes_candidate_id_a5610f85_fk_candidate_profiles_id` FOREIGN KEY (`candidate_id`) REFERENCES `candidate_profiles` (`id`);
CREATE INDEX `resumes_status_d023a824` ON `resumes` (`status`);

-- ---- applications.0001_initial ----
--
-- Create model Application
--
CREATE TABLE `applications` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `status` varchar(12) NOT NULL, `cover_letter` longtext NOT NULL, `match_score` double precision NULL, `recruiter_notes` longtext NOT NULL, `applied_at` datetime(6) NOT NULL, `updated_at` datetime(6) NOT NULL);

-- ---- applications.0002_initial ----
--
-- Add field candidate to application
--
ALTER TABLE `applications` ADD COLUMN `candidate_id` bigint NOT NULL , ADD CONSTRAINT `applications_candidate_id_f90db3c6_fk_candidate_profiles_id` FOREIGN KEY (`candidate_id`) REFERENCES `candidate_profiles`(`id`);
--
-- Add field job to application
--
ALTER TABLE `applications` ADD COLUMN `job_id` bigint NOT NULL , ADD CONSTRAINT `applications_job_id_9cc0e7d0_fk_jobs_id` FOREIGN KEY (`job_id`) REFERENCES `jobs`(`id`);
--
-- Add field resume to application
--
ALTER TABLE `applications` ADD COLUMN `resume_id` bigint NULL , ADD CONSTRAINT `applications_resume_id_b6b6c547_fk_resumes_id` FOREIGN KEY (`resume_id`) REFERENCES `resumes`(`id`);
--
-- Create index idx_app_status on field(s) status of model application
--
CREATE INDEX `idx_app_status` ON `applications` (`status`);
--
-- Create constraint uniq_application on model application
--
ALTER TABLE `applications` ADD CONSTRAINT `uniq_application` UNIQUE (`candidate_id`, `job_id`);

-- ---- recommendations.0001_initial ----
--
-- Create model ModelPrediction
--
CREATE TABLE `model_predictions` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `model_name` varchar(60) NOT NULL, `model_version` varchar(60) NOT NULL, `prediction` json NOT NULL, `confidence` double precision NULL, `created_at` datetime(6) NOT NULL, `candidate_id` bigint NOT NULL, `resume_id` bigint NULL);
--
-- Create model JobRecommendation
--
CREATE TABLE `job_recommendations` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `match_score` double precision NOT NULL, `components` json NOT NULL, `matched_skills` json NOT NULL, `missing_skills` json NOT NULL, `created_at` datetime(6) NOT NULL, `candidate_id` bigint NOT NULL, `job_id` bigint NOT NULL, CONSTRAINT `uniq_recommendation` UNIQUE (`candidate_id`, `job_id`));
ALTER TABLE `model_predictions` ADD CONSTRAINT `model_predictions_candidate_id_95b032f9_fk_candidate_profiles_id` FOREIGN KEY (`candidate_id`) REFERENCES `candidate_profiles` (`id`);
ALTER TABLE `model_predictions` ADD CONSTRAINT `model_predictions_resume_id_1f267958_fk_resumes_id` FOREIGN KEY (`resume_id`) REFERENCES `resumes` (`id`);
CREATE INDEX `model_predictions_model_name_a06f287e` ON `model_predictions` (`model_name`);
ALTER TABLE `job_recommendations` ADD CONSTRAINT `job_recommendations_candidate_id_3d748878_fk_candidate` FOREIGN KEY (`candidate_id`) REFERENCES `candidate_profiles` (`id`);
ALTER TABLE `job_recommendations` ADD CONSTRAINT `job_recommendations_job_id_76810183_fk_jobs_id` FOREIGN KEY (`job_id`) REFERENCES `jobs` (`id`);
CREATE INDEX `job_recommendations_match_score_086688ea` ON `job_recommendations` (`match_score`);

SET FOREIGN_KEY_CHECKS = 1;
