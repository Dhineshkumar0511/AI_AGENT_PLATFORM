"""Run simulation with synthetic data"""
import asyncio
import httpx
import json
import time
from datetime import datetime

API_URL = "http://localhost:8000"

async def run_simulation():
    """Simulate 5 concurrent exam sessions"""
    
    # Load synthetic data
    with open("data/synthetic/sessions.json") as f:
        sessions = json.load(f)
    
    # Take first 5 sessions for concurrent simulation
    test_sessions = sessions[:5]
    
    print(f"\n{'='*60}")
    print("🚀 SIMULATION STARTING")
    print(f"   Running {len(test_sessions)} concurrent sessions")
    print(f"{'='*60}\n")
    
    async with httpx.AsyncClient(timeout=60) as client:
        # Register candidates
        candidates = []
        for session in test_sessions:
            candidate = session["candidate"]
            try:
                response = await client.post(f"{API_URL}/api/v1/auth/register", json={
                    "email": candidate["email"],
                    "password": "Test123!",
                    "full_name": candidate["name"],
                    "role": "candidate"
                })
                if response.status_code == 200:
                    data = response.json()
                    candidates.append({
                        "session_data": session,
                        "token": data["access_token"],
                        "user": data["user"]
                    })
                    print(f"✅ Registered: {candidate['name']}")
                else:
                    # Try login if already exists
                    response = await client.post(f"{API_URL}/api/v1/auth/login", json={
                        "email": candidate["email"],
                        "password": "Test123!"
                    })
                    if response.status_code == 200:
                        data = response.json()
                        candidates.append({
                            "session_data": session,
                            "token": data["access_token"],
                            "user": data["user"]
                        })
                        print(f"✅ Logged in: {candidate['name']}")
            except Exception as e:
                print(f"❌ Failed to register {candidate['name']}: {e}")
        
        # Run concurrent sessions
        tasks = [simulate_session(client, c) for c in candidates]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Print results
        print(f"\n{'='*60}")
        print("📊 SIMULATION RESULTS")
        print(f"{'='*60}")
        
        flagged = 0
        for result in results:
            if isinstance(result, dict):
                print(f"\n{result['name']}:")
                print(f"   Status: {result['status']}")
                print(f"   Expected Flags: {result['expected_flags']}")
                print(f"   Actual Flagged: {result.get('flagged', False)}")
                if result.get('flagged'):
                    flagged += 1
            else:
                print(f"Error: {result}")
        
        print(f"\n📈 Detection Rate: {flagged}/{sum(1 for s in test_sessions if s['expected_flags'])} cheating sessions flagged")

async def simulate_session(client: httpx.AsyncClient, candidate_data: dict):
    """Simulate a single exam session"""
    session_data = candidate_data["session_data"]
    token = candidate_data["token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    candidate = session_data["candidate"]
    
    try:
        # Create session
        response = await client.post(
            f"{API_URL}/api/v1/sessions/",
            json={"exam_id": "exam-001-demo"},
            headers=headers
        )
        if response.status_code != 200:
            return {"name": candidate["name"], "status": "session_creation_failed", "expected_flags": session_data["expected_flags"]}
        
        session = response.json()
        session_id = session["id"]
        
        # Start session (give consent)
        response = await client.post(
            f"{API_URL}/api/v1/sessions/{session_id}/start",
            json={"consent_given": True},
            headers=headers
        )
        
        if response.status_code != 200:
            return {"name": candidate["name"], "status": "session_start_failed", "expected_flags": session_data["expected_flags"]}
        
        print(f"🎬 Session started: {candidate['name']}")
        
        # Simulate events
        for event in session_data["events"]:
            if event["type"] in ["face_away", "tab_hidden", "tab_visible", "face_present"]:
                await client.post(
                    f"{API_URL}/api/v1/proctoring/event",
                    json={
                        "session_id": session_id,
                        "event_type": event["type"],
                        "duration_seconds": event.get("duration_seconds"),
                        "confidence": 0.95
                    },
                    headers=headers
                )
                await asyncio.sleep(0.1)  # Small delay between events
        
        # Submit exam
        response = await client.post(
            f"{API_URL}/api/v1/sessions/{session_id}/submit",
            headers=headers
        )
        
        result_data = response.json() if response.status_code == 200 else {}
        
        return {
            "name": candidate["name"],
            "status": result_data.get("status", "unknown"),
            "expected_flags": session_data["expected_flags"],
            "flagged": result_data.get("status") == "under_review"
        }
        
    except Exception as e:
        return {"name": candidate["name"], "status": f"error: {e}", "expected_flags": session_data["expected_flags"]}

if __name__ == "__main__":
    # First generate test data
    import subprocess
    subprocess.run(["python", "scripts/generate_test_data.py"], check=True)
    
    # Then run simulation
    asyncio.run(run_simulation())
