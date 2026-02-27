"""Generate synthetic test data for simulation"""
import json
import random
from datetime import datetime, timedelta
import os

def generate_candidates():
    """Generate 10 synthetic candidates with sessions"""
    
    candidates = [
        {"name": "Alice Johnson", "email": "alice.johnson@email.com", "honest": True},
        {"name": "Bob Smith", "email": "bob.smith@email.com", "honest": True},
        {"name": "Carol Williams", "email": "carol.williams@email.com", "honest": True},
        {"name": "David Brown", "email": "david.brown@email.com", "honest": True},
        {"name": "Eve Davis", "email": "eve.davis@email.com", "honest": True},
        {"name": "Frank Miller", "email": "frank.miller@email.com", "honest": True},
        {"name": "Grace Wilson", "email": "grace.wilson@email.com", "honest": False, "cheat_type": "tab_switch"},
        {"name": "Henry Moore", "email": "henry.moore@email.com", "honest": False, "cheat_type": "face_away"},
        {"name": "Ivy Taylor", "email": "ivy.taylor@email.com", "honest": False, "cheat_type": "multiple"},
        {"name": "Jack Anderson", "email": "jack.anderson@email.com", "honest": False, "cheat_type": "plagiarism"},
    ]
    
    sessions = []
    
    for i, candidate in enumerate(candidates):
        session_id = f"session-{i+1:03d}"
        start_time = datetime.utcnow() - timedelta(hours=random.randint(1, 48))
        
        session = {
            "session_id": session_id,
            "candidate": candidate,
            "started_at": start_time.isoformat(),
            "submitted_at": (start_time + timedelta(minutes=random.randint(30, 55))).isoformat(),
            "events": generate_events(candidate, start_time),
            "answers": generate_answers(candidate),
            "expected_flags": not candidate["honest"]
        }
        
        sessions.append(session)
    
    return sessions

def generate_events(candidate, start_time):
    """Generate proctoring events for a session"""
    events = [
        {"type": "session_start", "timestamp": start_time.isoformat()}
    ]
    
    current_time = start_time
    
    if candidate["honest"]:
        # Honest candidate: occasional brief look-aways, no tab switches
        for _ in range(random.randint(2, 5)):
            current_time += timedelta(seconds=random.randint(60, 300))
            events.append({
                "type": "face_away",
                "timestamp": current_time.isoformat(),
                "duration_seconds": random.uniform(1, 8)  # Brief, under threshold
            })
            events.append({
                "type": "face_present",
                "timestamp": (current_time + timedelta(seconds=5)).isoformat()
            })
    else:
        # Cheating candidate
        cheat_type = candidate.get("cheat_type", "tab_switch")
        
        if cheat_type == "tab_switch":
            # Multiple tab switches
            for _ in range(random.randint(4, 8)):
                current_time += timedelta(seconds=random.randint(30, 180))
                events.append({
                    "type": "tab_hidden",
                    "timestamp": current_time.isoformat()
                })
                current_time += timedelta(seconds=random.randint(5, 30))
                events.append({
                    "type": "tab_visible",
                    "timestamp": current_time.isoformat()
                })
        
        elif cheat_type == "face_away":
            # Long periods of face away
            for _ in range(random.randint(3, 5)):
                current_time += timedelta(seconds=random.randint(60, 180))
                events.append({
                    "type": "face_away",
                    "timestamp": current_time.isoformat(),
                    "duration_seconds": random.uniform(15, 45)  # Above threshold
                })
                events.append({
                    "type": "face_present",
                    "timestamp": (current_time + timedelta(seconds=30)).isoformat()
                })
        
        elif cheat_type == "multiple":
            # Combination of violations
            for _ in range(3):
                current_time += timedelta(seconds=random.randint(60, 120))
                events.append({
                    "type": "face_away",
                    "timestamp": current_time.isoformat(),
                    "duration_seconds": random.uniform(12, 25)
                })
                current_time += timedelta(seconds=random.randint(30, 60))
                events.append({
                    "type": "tab_hidden",
                    "timestamp": current_time.isoformat()
                })
                events.append({
                    "type": "tab_visible",
                    "timestamp": (current_time + timedelta(seconds=15)).isoformat()
                })
    
    # Add submission events
    current_time += timedelta(seconds=random.randint(60, 300))
    for i in range(7):
        events.append({
            "type": "answer_submitted",
            "timestamp": current_time.isoformat(),
            "question_id": f"q{i+1}"
        })
        current_time += timedelta(seconds=random.randint(120, 480))
    
    events.append({
        "type": "session_end",
        "timestamp": current_time.isoformat()
    })
    
    return events

def generate_answers(candidate):
    """Generate code submissions for a candidate"""
    
    # Correct solution
    correct_two_sum = '''def two_sum(nums, target):
    seen = {}
    for i, num in enumerate(nums):
        complement = target - num
        if complement in seen:
            return [seen[complement], i]
        seen[num] = i
    return []

nums = list(map(int, input().split()))
target = int(input())
result = two_sum(nums, target)
print(result[0], result[1])'''

    correct_palindrome = '''def is_palindrome(s):
    cleaned = ''.join(c.lower() for c in s if c.isalnum())
    return cleaned == cleaned[::-1]

s = input()
print(is_palindrome(s))'''

    # Plagiarized solution (slightly different variable names but same structure)
    plagiarized_two_sum = '''def two_sum(numbers, t):
    lookup = {}
    for idx, n in enumerate(numbers):
        comp = t - n
        if comp in lookup:
            return [lookup[comp], idx]
        lookup[n] = idx
    return []

numbers = list(map(int, input().split()))
t = int(input())
res = two_sum(numbers, t)
print(res[0], res[1])'''

    if candidate["honest"]:
        mcq_correct = random.randint(3, 5)
        return {
            "mcq": {
                "correct": mcq_correct,
                "total": 5,
                "answers": [random.randint(0, 3) for _ in range(5)]
            },
            "coding": [
                {
                    "question_id": "q6-code",
                    "code": correct_two_sum,
                    "tests_passed": random.randint(3, 4),
                    "tests_total": 4
                },
                {
                    "question_id": "q7-code",
                    "code": correct_palindrome,
                    "tests_passed": random.randint(3, 4),
                    "tests_total": 4
                }
            ]
        }
    else:
        if candidate.get("cheat_type") == "plagiarism":
            return {
                "mcq": {
                    "correct": 5,
                    "total": 5,
                    "answers": [2, 0, 2, 1, 2]  # All correct (suspicious)
                },
                "coding": [
                    {
                        "question_id": "q6-code",
                        "code": plagiarized_two_sum,
                        "tests_passed": 4,
                        "tests_total": 4,
                        "plagiarism_flag": True
                    },
                    {
                        "question_id": "q7-code",
                        "code": correct_palindrome,
                        "tests_passed": 4,
                        "tests_total": 4
                    }
                ]
            }
        else:
            return {
                "mcq": {
                    "correct": random.randint(2, 4),
                    "total": 5,
                    "answers": [random.randint(0, 3) for _ in range(5)]
                },
                "coding": [
                    {
                        "question_id": "q6-code",
                        "code": correct_two_sum if random.random() > 0.3 else "# incomplete",
                        "tests_passed": random.randint(1, 3),
                        "tests_total": 4
                    },
                    {
                        "question_id": "q7-code",
                        "code": correct_palindrome if random.random() > 0.3 else "# incomplete",
                        "tests_passed": random.randint(1, 3),
                        "tests_total": 4
                    }
                ]
            }

def main():
    sessions = generate_candidates()
    
    # Create output directory
    os.makedirs("data/synthetic", exist_ok=True)
    
    # Save sessions
    with open("data/synthetic/sessions.json", "w") as f:
        json.dump(sessions, f, indent=2)
    
    # Generate summary
    summary = {
        "total_sessions": len(sessions),
        "honest_sessions": sum(1 for s in sessions if s["candidate"]["honest"]),
        "cheating_sessions": sum(1 for s in sessions if not s["candidate"]["honest"]),
        "expected_detection_targets": [
            s["session_id"] for s in sessions if not s["candidate"]["honest"]
        ]
    }
    
    with open("data/synthetic/summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    
    print("✅ Generated synthetic test data:")
    print(f"   - {summary['total_sessions']} total sessions")
    print(f"   - {summary['honest_sessions']} honest sessions")
    print(f"   - {summary['cheating_sessions']} cheating sessions")
    print(f"   - Saved to data/synthetic/")

if __name__ == "__main__":
    main()
