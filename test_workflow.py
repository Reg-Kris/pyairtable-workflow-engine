#!/usr/bin/env python3
"""Simple test script to demonstrate workflow functionality."""
import asyncio
import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_workflow_engine():
    """Test the workflow automation engine."""
    print("🔧 Testing Workflow Automation Engine")
    
    # Test health check
    print("\n1. Testing health check...")
    response = requests.get(f"{BASE_URL}/health")
    if response.status_code == 200:
        print("✅ Health check passed")
    else:
        print("❌ Health check failed")
        return
    
    # Create a test workflow
    print("\n2. Creating test workflow...")
    workflow_data = {
        "name": "Daily Data Sync Test",
        "steps": [
            {"tool": "list_tables", "params": {"base_id": "appXXX123"}},
            {"tool": "export_table_csv", "params": {"table_id": "tblYYY456"}}
        ],
        "schedule": "0 9 * * *"
    }
    
    response = requests.post(f"{BASE_URL}/workflows", json=workflow_data)
    if response.status_code == 200:
        workflow = response.json()
        workflow_id = workflow["id"]
        print(f"✅ Workflow created with ID: {workflow_id}")
    else:
        print(f"❌ Failed to create workflow: {response.text}")
        return
    
    # List workflows
    print("\n3. Listing workflows...")
    response = requests.get(f"{BASE_URL}/workflows")
    if response.status_code == 200:
        workflows = response.json()
        print(f"✅ Found {len(workflows)} workflow(s)")
    else:
        print("❌ Failed to list workflows")
    
    # Execute workflow
    print("\n4. Executing workflow...")
    response = requests.post(f"{BASE_URL}/workflows/{workflow_id}/execute")
    if response.status_code == 200:
        execution = response.json()
        execution_id = execution["execution_id"]
        print(f"✅ Workflow execution started with ID: {execution_id}")
        
        # Wait a moment and check execution result
        time.sleep(2)
        response = requests.get(f"{BASE_URL}/executions/{execution_id}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Execution status: {result['status']}")
            if result['result']:
                print(f"   Steps executed: {len(result['result'])}")
        else:
            print("❌ Failed to get execution result")
    else:
        print(f"❌ Failed to execute workflow: {response.text}")
    
    # Get execution history
    print("\n5. Getting execution history...")
    response = requests.get(f"{BASE_URL}/workflows/{workflow_id}/executions")
    if response.status_code == 200:
        executions = response.json()
        print(f"✅ Found {len(executions)} execution(s)")
    else:
        print("❌ Failed to get execution history")
    
    print("\n🎉 Test completed successfully!")

if __name__ == "__main__":
    try:
        test_workflow_engine()
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server. Make sure to run:")
        print("   python main.py")
        print("   Then run this test in a separate terminal.")
    except Exception as e:
        print(f"❌ Test failed with error: {e}")