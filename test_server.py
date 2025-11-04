#!/usr/bin/env python3
"""
Test script for Leneda MCP Server
"""

import os
import sys
import json
import asyncio
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(__file__))

try:
    from server import api_client
except ImportError:
    print("Error: Could not import server. Make sure dependencies are installed:")
    print("  pip3 install -r requirements.txt")
    sys.exit(1)

async def test_credentials():
    """Check environment variables"""
    print("\n" + "="*60)
    print("Testing Leneda API Configuration")
    print("="*60)
    
    api_key = os.getenv("LENEDA_API_KEY", "")
    energy_id = os.getenv("LENEDA_ENERGY_ID", "")
    metering_point = os.getenv("LENEDA_DEFAULT_METERING_POINT", "")
    
    if not api_key:
        print("❌ LENEDA_API_KEY not set")
        return None
    print(f"✓ API Key: {api_key[:10]}...")
    
    if not energy_id:
        print("❌ LENEDA_ENERGY_ID not set")
        return None
    print(f"✓ Energy ID: {energy_id}")
    
    if not metering_point:
        print("⚠️  LENEDA_DEFAULT_METERING_POINT not set")
        return None
    print(f"✓ Metering Point: {metering_point}")
    
    return metering_point

async def test_aggregated(metering_point):
    """Test aggregated API"""
    print("\n📊 Testing Aggregated Data API")
    print("-"*60)
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=7)
    
    print(f"Period: {start_date} to {end_date}")
    print(f"OBIS: active_power_export")
    
    try:
        result = await api_client.get_aggregated_time_series(
            metering_point=metering_point,
            obis_code="1-1:2.29.0",
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
            aggregation_level="Day",
            transformation_mode="Average"
        )
        print("✓ Success!")
        print(f"Data points: {len(result.get('aggregatedTimeSeries', []))}")
        return True
    except Exception as e:
        print(f"❌ Failed: {e}")
        return False

async def test_detailed(metering_point):
    """Test detailed API"""
    print("\n📈 Testing Detailed Time-Series API")
    print("-"*60)
    
    end_time = datetime.now()
    start_time = end_time - timedelta(hours=2)
    
    print(f"Period: Last 2 hours")
    
    try:
        result = await api_client.get_time_series(
            metering_point=metering_point,
            obis_code="1-1:2.29.0",
            start_datetime=start_time.isoformat() + "Z",
            end_datetime=end_time.isoformat() + "Z"
        )
        items = result.get("items", [])
        print(f"✓ Success!")
        print(f"Data points: {len(items)}")
        return True
    except Exception as e:
        print(f"❌ Failed: {e}")
        return False

async def main():
    # Load .env
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()
    
    metering_point = await test_credentials()
    if not metering_point:
        print("\n❌ Configuration incomplete. Please:")
        print("1. Copy .env.example to .env")
        print("2. Add your Leneda API credentials")
        return
    
    agg_ok = await test_aggregated(metering_point)
    det_ok = await test_detailed(metering_point)
    
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    print(f"{'✓' if agg_ok else '❌'} Aggregated API")
    print(f"{'✓' if det_ok else '❌'} Detailed API")
    
    if agg_ok and det_ok:
        print("\n✅ All tests passed! Ready for Claude Desktop.")
    else:
        print("\n⚠️  Some tests failed. Check your credentials and API access.")

if __name__ == "__main__":
    asyncio.run(main())
