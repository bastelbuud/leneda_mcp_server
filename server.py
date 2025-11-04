#!/usr/bin/env python3
"""
Leneda Energy MCP Server
Provides access to energy metering data from the Leneda API
Supports both detailed time-series and aggregated data
"""

import os
import json
from datetime import datetime, timedelta
from typing import Any, Optional, List, Dict
import asyncio
import httpx
from mcp.server.models import InitializationOptions
import mcp.types as types
from mcp.server import NotificationOptions, Server
import mcp.server.stdio

# API Configuration
API_BASE_URL = "https://api.leneda.eu/api"
API_KEY = os.getenv("LENEDA_API_KEY", "")
ENERGY_ID = os.getenv("LENEDA_ENERGY_ID", "")

# Default metering point (can be overridden)
DEFAULT_METERING_POINT = os.getenv("LENEDA_DEFAULT_METERING_POINT", "")

# Common OBIS codes for energy metering
OBIS_CODES = {
    "active_energy_import": "1-1:1.8.0",
    "active_energy_export": "1-1:2.8.0",
    "active_power_import": "1-1:1.29.0",
    "active_power_export": "1-1:2.29.0",
    "reactive_energy_import": "1-1:3.8.0",
    "reactive_energy_export": "1-1:4.8.0",
}

# Aggregation levels
AGGREGATION_LEVELS = ["QuarterHour", "Hour", "Day", "Month", "Year", "Infinite"]

# Transformation modes
TRANSFORMATION_MODES = ["Accumulation", "Average", "Maximum", "Minimum"]

server = Server("leneda-energy-server")


class LenedaAPIClient:
    """Client for interacting with Leneda API"""
    
    def __init__(self, api_key: str, energy_id: str):
        self.api_key = api_key
        self.energy_id = energy_id
        self.base_url = API_BASE_URL
        
    def _get_headers(self) -> Dict[str, str]:
        """Get required API headers"""
        return {
            "X-API-KEY": self.api_key,
            "X-ENERGY-ID": self.energy_id,
            "Accept": "application/json"
        }
    
    async def get_time_series(
        self,
        metering_point: str,
        obis_code: str,
        start_datetime: str,
        end_datetime: str
    ) -> Dict[str, Any]:
        """
        Get detailed time-series data
        
        Args:
            metering_point: Metering point code
            obis_code: OBIS code for the measurement type
            start_datetime: Start date/time in ISO format (e.g., "2024-01-01T01:00:00Z")
            end_datetime: End date/time in ISO format
            
        Returns:
            Dict containing time-series data with items array
        """
        url = f"{self.base_url}/metering-points/{metering_point}/time-series"
        params = {
            "startDateTime": start_datetime,
            "endDateTime": end_datetime,
            "obisCode": obis_code
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                url,
                params=params,
                headers=self._get_headers()
            )
            response.raise_for_status()
            return response.json()
    
    async def get_aggregated_time_series(
        self,
        metering_point: str,
        obis_code: str,
        start_date: str,
        end_date: str,
        aggregation_level: str = "Day",
        transformation_mode: str = "Accumulation"
    ) -> Dict[str, Any]:
        """
        Get aggregated time-series data
        
        Args:
            metering_point: Metering point code
            obis_code: OBIS code for the measurement type
            start_date: Start date (e.g., "2025-01-01")
            end_date: End date (e.g., "2025-01-31")
            aggregation_level: One of QuarterHour, Hour, Day, Month, Year, Infinite
            transformation_mode: One of Accumulation, Average, Maximum, Minimum
            
        Returns:
            Dict containing aggregated time-series data
        """
        url = f"{self.base_url}/metering-points/{metering_point}/time-series/aggregated"
        params = {
            "obisCode": obis_code,
            "startDate": start_date,
            "endDate": end_date,
            "aggregationLevel": aggregation_level,
            "transformationMode": transformation_mode
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                url,
                params=params,
                headers=self._get_headers()
            )
            response.raise_for_status()
            return response.json()


# Initialize API client
api_client = LenedaAPIClient(API_KEY, ENERGY_ID)


@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """List available tools"""
    return [
        types.Tool(
            name="get_detailed_energy_data",
            description="""Get detailed time-series energy data from Leneda API with 15-minute intervals.
            
Use this when you need granular data points (e.g., "show me power consumption every 15 minutes").

Parameters:
- metering_point: The metering point code (optional, uses default if not provided)
- obis_code: Measurement type code or name (e.g., "1-1:2.29.0" or "active_power_export")
- start_datetime: Start date/time in ISO format (e.g., "2024-01-01T01:00:00Z")
- end_datetime: End date/time in ISO format (e.g., "2024-01-10T01:00:00Z")

Common OBIS codes:
- active_energy_import (1-1:1.8.0): Total energy consumed
- active_energy_export (1-1:2.8.0): Total energy produced/exported
- active_power_import (1-1:1.29.0): Current power consumption
- active_power_export (1-1:2.29.0): Current power production""",
            inputSchema={
                "type": "object",
                "properties": {
                    "metering_point": {
                        "type": "string",
                        "description": f"Metering point code (default: {DEFAULT_METERING_POINT})"
                    },
                    "obis_code": {
                        "type": "string",
                        "description": "OBIS code or friendly name (e.g., 'active_power_export' or '1-1:2.29.0')"
                    },
                    "start_datetime": {
                        "type": "string",
                        "description": "Start date/time in ISO format (e.g., '2024-01-01T01:00:00Z')"
                    },
                    "end_datetime": {
                        "type": "string",
                        "description": "End date/time in ISO format (e.g., '2024-01-10T01:00:00Z')"
                    }
                },
                "required": ["obis_code", "start_datetime", "end_datetime"]
            }
        ),
        types.Tool(
            name="get_aggregated_energy_data",
            description="""Get aggregated energy data from Leneda API (totals, averages, etc.).

Use this when you need summarized data (e.g., "total consumption for January", "daily average power").

Parameters:
- metering_point: The metering point code (optional, uses default if not provided)
- obis_code: Measurement type code or name
- start_date: Start date (e.g., "2025-01-01")
- end_date: End date (e.g., "2025-01-31")
- aggregation_level: How to group data (Day, Month, Year, Infinite for total period)
- transformation_mode: How to calculate (Accumulation for totals, Average, Maximum, Minimum)

Aggregation Levels:
- QuarterHour: 15-minute intervals
- Hour: Hourly aggregation
- Day: Daily aggregation
- Month: Monthly aggregation
- Year: Yearly aggregation
- Infinite: Single value for entire period

Transformation Modes:
- Accumulation: Sum of all values (for energy totals)
- Average: Average value over period
- Maximum: Peak value
- Minimum: Lowest value""",
            inputSchema={
                "type": "object",
                "properties": {
                    "metering_point": {
                        "type": "string",
                        "description": f"Metering point code (default: {DEFAULT_METERING_POINT})"
                    },
                    "obis_code": {
                        "type": "string",
                        "description": "OBIS code or friendly name"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Start date (e.g., '2025-01-01')"
                    },
                    "end_date": {
                        "type": "string",
                        "description": "End date (e.g., '2025-01-31')"
                    },
                    "aggregation_level": {
                        "type": "string",
                        "enum": AGGREGATION_LEVELS,
                        "description": "Aggregation level (default: Day)",
                        "default": "Day"
                    },
                    "transformation_mode": {
                        "type": "string",
                        "enum": TRANSFORMATION_MODES,
                        "description": "How to calculate values (default: Accumulation)",
                        "default": "Accumulation"
                    }
                },
                "required": ["obis_code", "start_date", "end_date"]
            }
        ),
        types.Tool(
            name="list_obis_codes",
            description="List common OBIS codes and their meanings for energy metering",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
    ]


@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict | None
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    """Handle tool execution requests"""
    
    if not API_KEY or not ENERGY_ID:
        return [
            types.TextContent(
                type="text",
                text="Error: API credentials not configured. Please set LENEDA_API_KEY and LENEDA_ENERGY_ID environment variables."
            )
        ]
    
    try:
        if name == "get_detailed_energy_data":
            # Get parameters
            metering_point = arguments.get("metering_point", DEFAULT_METERING_POINT)
            obis_code_input = arguments.get("obis_code", "")
            start_datetime = arguments.get("start_datetime", "")
            end_datetime = arguments.get("end_datetime", "")
            
            if not metering_point:
                return [
                    types.TextContent(
                        type="text",
                        text="Error: No metering point specified and no default configured. Please provide a metering_point or set LENEDA_DEFAULT_METERING_POINT."
                    )
                ]
            
            # Resolve OBIS code from friendly name if needed
            obis_code = OBIS_CODES.get(obis_code_input, obis_code_input)
            
            # Fetch data
            result = await api_client.get_time_series(
                metering_point=metering_point,
                obis_code=obis_code,
                start_datetime=start_datetime,
                end_datetime=end_datetime
            )
            
            # Calculate summary statistics
            items = result.get("items", [])
            if items:
                values = [item["value"] for item in items]
                total = sum(values)
                average = total / len(values)
                maximum = max(values)
                minimum = min(values)
                
                summary = f"""
Energy Data Summary:
-------------------
Metering Point: {result.get('meteringPointCode', metering_point)}
OBIS Code: {result.get('obisCode', obis_code)}
Interval: {result.get('intervalLength', 'N/A')}
Unit: {result.get('unit', 'N/A')}
Period: {start_datetime} to {end_datetime}

Data Points: {len(items)}
Total: {total:.2f} {result.get('unit', '')}
Average: {average:.2f} {result.get('unit', '')}
Maximum: {maximum:.2f} {result.get('unit', '')}
Minimum: {minimum:.2f} {result.get('unit', '')}

Raw Data:
{json.dumps(result, indent=2)}
"""
            else:
                summary = f"No data found for the specified period.\n\nRaw Response:\n{json.dumps(result, indent=2)}"
            
            return [types.TextContent(type="text", text=summary)]
        
        elif name == "get_aggregated_energy_data":
            # Get parameters
            metering_point = arguments.get("metering_point", DEFAULT_METERING_POINT)
            obis_code_input = arguments.get("obis_code", "")
            start_date = arguments.get("start_date", "")
            end_date = arguments.get("end_date", "")
            aggregation_level = arguments.get("aggregation_level", "Day")
            transformation_mode = arguments.get("transformation_mode", "Accumulation")
            
            if not metering_point:
                return [
                    types.TextContent(
                        type="text",
                        text="Error: No metering point specified and no default configured. Please provide a metering_point or set LENEDA_DEFAULT_METERING_POINT."
                    )
                ]
            
            # Resolve OBIS code from friendly name if needed
            obis_code = OBIS_CODES.get(obis_code_input, obis_code_input)
            
            # Fetch data
            result = await api_client.get_aggregated_time_series(
                metering_point=metering_point,
                obis_code=obis_code,
                start_date=start_date,
                end_date=end_date,
                aggregation_level=aggregation_level,
                transformation_mode=transformation_mode
            )
            
            # Format aggregated data
            aggregated_series = result.get("aggregatedTimeSeries", [])
            unit = result.get("unit", "")
            
            if aggregated_series:
                summary_lines = [
                    "Aggregated Energy Data:",
                    "----------------------",
                    f"Metering Point: {metering_point}",
                    f"OBIS Code: {obis_code}",
                    f"Period: {start_date} to {end_date}",
                    f"Aggregation: {aggregation_level}",
                    f"Transformation: {transformation_mode}",
                    f"Unit: {unit}",
                    "",
                    "Results:"
                ]
                
                for item in aggregated_series:
                    value = item.get("value", 0)
                    started = item.get("startedAt", "")
                    ended = item.get("endedAt", "")
                    calculated = item.get("calculated", False)
                    
                    summary_lines.append(
                        f"  • {value:.2f} {unit} (from {started} to {ended})"
                    )
                    if calculated:
                        summary_lines.append("    [Calculated value]")
                
                # Add total if multiple periods
                if len(aggregated_series) > 1:
                    total = sum(item.get("value", 0) for item in aggregated_series)
                    summary_lines.append(f"\nGrand Total: {total:.2f} {unit}")
                
                summary_lines.append(f"\nRaw Data:\n{json.dumps(result, indent=2)}")
                summary = "\n".join(summary_lines)
            else:
                summary = f"No data found for the specified period.\n\nRaw Response:\n{json.dumps(result, indent=2)}"
            
            return [types.TextContent(type="text", text=summary)]
        
        elif name == "list_obis_codes":
            codes_info = """
Common OBIS Codes for Energy Metering:
======================================

Energy Codes (kWh - cumulative):
- 1-1:1.8.0 (active_energy_import): Total energy imported/consumed
- 1-1:2.8.0 (active_energy_export): Total energy exported/produced
- 1-1:3.8.0 (reactive_energy_import): Reactive energy imported
- 1-1:4.8.0 (reactive_energy_export): Reactive energy exported

Power Codes (kW - instantaneous):
- 1-1:1.29.0 (active_power_import): Current power consumption
- 1-1:2.29.0 (active_power_export): Current power production

Usage Tips:
-----------
1. For TOTALS (e.g., "total consumption in January"):
   - Use get_aggregated_energy_data
   - Use energy codes (1.8.0 or 2.8.0)
   - Set aggregation_level="Infinite"
   - Set transformation_mode="Accumulation"

2. For AVERAGES (e.g., "average daily power"):
   - Use get_aggregated_energy_data
   - Use power codes (1.29.0 or 2.29.0)
   - Set aggregation_level="Day"
   - Set transformation_mode="Average"

3. For DETAILED DATA (e.g., "15-minute intervals"):
   - Use get_detailed_energy_data
   - Returns all measurement points

4. You can use either:
   - Full OBIS code: "1-1:2.29.0"
   - Friendly name: "active_power_export"
"""
            return [types.TextContent(type="text", text=codes_info)]
        
        else:
            return [
                types.TextContent(
                    type="text",
                    text=f"Error: Unknown tool '{name}'"
                )
            ]
    
    except httpx.HTTPStatusError as e:
        error_msg = f"API Error: {e.response.status_code}\n{e.response.text}"
        return [types.TextContent(type="text", text=error_msg)]
    except Exception as e:
        error_msg = f"Error: {str(e)}"
        return [types.TextContent(type="text", text=error_msg)]


async def main():
    """Main entry point for the server"""
    # Run the server using stdin/stdout streams
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="leneda-energy-server",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
