# Quick Start Guide - Leneda MCP Server

## Setup in 5 Steps

### 1. Install Dependencies
```bash
cd ~/claudefiles/leneda-mcp-server
pip3 install -r requirements.txt
```

### 2. Configure Credentials
```bash
cp .env.example .env
nano .env
```
Add your Leneda API credentials.

### 3. Test the Server
```bash
python3 test_server.py
```

### 4. Configure Claude Desktop
Edit: `~/Library/Application Support/Claude/claude_desktop_config.json`

Copy from `claude_desktop_config.example.json` and add your credentials.

### 5. Restart Claude Desktop
Completely quit and reopen Claude Desktop.

## Example Queries

Ask Claude:
- "What was my total energy consumption in January 2025?"
- "Show me my average daily power production last week"
- "What was my peak power export yesterday?"

## OBIS Codes

Use friendly names:
- `active_energy_import` - Energy consumed (kWh)
- `active_energy_export` - Energy produced (kWh)
- `active_power_import` - Current consumption (kW)
- `active_power_export` - Current production (kW)

Or use codes like `1-1:2.29.0` directly.

## Troubleshooting

Run test: `python3 test_server.py`

Check logs: `~/Library/Logs/Claude/mcp*.log`
