-- PostgreSQL initialization script
-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create default admin user (password: admin123)
INSERT INTO users (id, email, hashed_password, full_name, role, is_active, is_verified, proctoring_consent, created_at, updated_at)
VALUES (
    uuid_generate_v4()::text,
    'admin@proctor.ai',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4/X4/X4/X4/X4/X4',
    'Admin User',
    'admin',
    true,
    true,
    true,
    NOW(),
    NOW()
) ON CONFLICT (email) DO NOTHING;

-- Create sample reviewer
INSERT INTO users (id, email, hashed_password, full_name, role, is_active, is_verified, proctoring_consent, created_at, updated_at)
VALUES (
    uuid_generate_v4()::text,
    'reviewer@proctor.ai',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4/X4/X4/X4/X4/X4',
    'Review Manager',
    'reviewer',
    true,
    true,
    true,
    NOW(),
    NOW()
) ON CONFLICT (email) DO NOTHING;

-- Create sample exam
INSERT INTO exams (id, title, description, time_limit_minutes, passing_score, mcq_count, coding_count, proctoring_enabled, face_detection_enabled, screen_capture_enabled, is_active, created_at, updated_at)
VALUES (
    'exam-001-demo',
    'Python Developer Assessment',
    'Comprehensive assessment covering Python fundamentals, data structures, and coding skills. Includes 5 multiple choice questions and 2 coding challenges.',
    60,
    70.0,
    5,
    2,
    true,
    true,
    true,
    true,
    NOW(),
    NOW()
) ON CONFLICT DO NOTHING;

-- MCQ Questions
INSERT INTO exam_questions (id, exam_id, question_type, title, description, difficulty, options, correct_option_index, points, order_index, created_at)
VALUES 
('q1-mcq', 'exam-001-demo', 'mcq', 'Python Data Types', 'Which of the following is NOT a valid Python data type?', 'easy', '["int", "str", "char", "float"]', 2, 1.0, 0, NOW()),
('q2-mcq', 'exam-001-demo', 'mcq', 'List Comprehension', 'What is the output of: [x**2 for x in range(3)]?', 'easy', '["[0, 1, 4]", "[1, 4, 9]", "[0, 1, 2]", "[1, 2, 3]"]', 0, 1.0, 1, NOW()),
('q3-mcq', 'exam-001-demo', 'mcq', 'Dictionary Methods', 'Which method returns all keys from a dictionary?', 'easy', '[".items()", ".values()", ".keys()", ".get()"]', 2, 1.0, 2, NOW()),
('q4-mcq', 'exam-001-demo', 'mcq', 'Exception Handling', 'Which keyword is used to handle exceptions in Python?', 'medium', '["catch", "except", "handle", "error"]', 1, 1.0, 3, NOW()),
('q5-mcq', 'exam-001-demo', 'mcq', 'Time Complexity', 'What is the average time complexity of searching in a hash table?', 'medium', '["O(n)", "O(log n)", "O(1)", "O(n²)"]', 2, 1.0, 4, NOW())
ON CONFLICT DO NOTHING;

-- Coding Questions
INSERT INTO exam_questions (id, exam_id, question_type, title, description, difficulty, starter_code, test_cases, hidden_test_cases, time_limit_seconds, memory_limit_mb, points, order_index, created_at)
VALUES 
('q6-code', 'exam-001-demo', 'coding', 'Two Sum', 
'Given an array of integers nums and an integer target, return indices of the two numbers such that they add up to target.

You may assume that each input would have exactly one solution, and you may not use the same element twice.

Example:
Input: nums = [2,7,11,15], target = 9
Output: [0, 1] (because nums[0] + nums[1] == 9)

Print the result as two space-separated indices.', 
'medium',
'def two_sum(nums, target):
    # Write your solution here
    pass

# Read input
nums = list(map(int, input().split()))
target = int(input())

# Call function and print result
result = two_sum(nums, target)
print(result[0], result[1])',
'[{"input": "2 7 11 15\n9", "expected_output": "0 1"}, {"input": "3 2 4\n6", "expected_output": "1 2"}]',
'[{"input": "3 3\n6", "expected_output": "0 1"}, {"input": "1 5 3 8 2\n10", "expected_output": "1 3"}]',
10, 256, 2.0, 5, NOW()),

('q7-code', 'exam-001-demo', 'coding', 'Palindrome Check',
'Write a function to check if a given string is a palindrome. A palindrome is a string that reads the same forward and backward.

Ignore case and non-alphanumeric characters.

Example:
Input: "A man, a plan, a canal: Panama"
Output: True

Print "True" if palindrome, "False" otherwise.',
'easy',
'def is_palindrome(s):
    # Write your solution here
    pass

# Read input
s = input()

# Call function and print result
print(is_palindrome(s))',
'[{"input": "A man, a plan, a canal: Panama", "expected_output": "True"}, {"input": "race a car", "expected_output": "False"}]',
'[{"input": "Was it a car or a cat I saw", "expected_output": "True"}, {"input": "hello", "expected_output": "False"}]',
10, 256, 2.0, 6, NOW())
ON CONFLICT DO NOTHING;
