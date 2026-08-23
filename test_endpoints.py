import asyncio
import json
import requests
import websockets
import argparse

def test_rest_endpoints(base_url):
    endpoints = [
        "/api/status",
        "/api/users",
        "/api/slots",
        "/api/bookings",
        "/api/forecast",
        "/api/telemetry/snapshot",
        "/api/audit/ledger"
    ]
    
    print("="*50)
    print("Testing REST Endpoints")
    print("="*50)
    
    all_passed = True
    for ep in endpoints:
        url = f"{base_url}{ep}"
        try:
            res = requests.get(url)
            if res.status_code == 200:
                print(f"[PASS] {ep} (HTTP {res.status_code})")
            else:
                print(f"[FAIL] {ep} (HTTP {res.status_code})")
                all_passed = False
        except Exception as e:
            print(f"[FAIL] {ep} - {str(e)}")
            all_passed = False
            
    return all_passed

async def test_websocket(base_url):
    ws_url = base_url.replace("http://", "ws://").replace("https://", "wss://") + "/ws/telemetry"
    print("="*50)
    print("Testing WebSocket Telemetry")
    print("="*50)
    
    try:
        async with websockets.connect(ws_url) as websocket:
            print(f"[*] Connected to {ws_url}")
            
            # Wait for the first payload
            message = await websocket.recv()
            data = json.loads(message)
            if "timestamp" in data and "safety" in data:
                print(f"[PASS] WebSocket telemetry received successfully")
                return True
            else:
                print(f"[FAIL] WebSocket telemetry payload missing expected keys")
                return False
    except Exception as e:
        print(f"[FAIL] WebSocket error: {str(e)}")
        return False

async def main():
    parser = argparse.ArgumentParser(description="Test SportIQ-OS API Endpoints")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="Base URL of the application")
    args = parser.parse_args()
    
    base_url = args.url.rstrip("/")
    
    rest_passed = test_rest_endpoints(base_url)
    ws_passed = await test_websocket(base_url)
    
    print("="*50)
    if rest_passed and ws_passed:
        print("ALL TESTS PASSED SUCCESSFULLY! ✅")
    else:
        print("SOME TESTS FAILED! ❌")

if __name__ == "__main__":
    asyncio.run(main())
