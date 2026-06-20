# Multiple Search MCP (FSR v3) - Installation Guide

This guide will help you install and configure the Multiple Search MCP server for your favorite AI coding assistants.

## 1. Prerequisites
- Python 3.10+
- `uv` or `pip`

## 2. Setup the Project

1. Clone the repository:
   ```bash
   git clone https://github.com/suxiaoxinggz/multiple-search-premium.git
   cd multiple-search-premium
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. Setup environment variables:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and insert your API keys for the providers you want to use. You only need to configure the keys for the providers you want to activate.

## 3. Configuring AI Clients

Below are the configurations for mainstream AI coding assistants. 
**Important**: Replace `/path/to/multiple-search-premium` with the **absolute path** to your cloned repository, and replace `<YOUR_API_KEY>` with your actual API keys.

### 3.1 Claude Code

Run the following command globally in your terminal:

```bash
claude mcp add -s user multiple-search -e FIRECRAWL_API_KEYS=<YOUR_API_KEY> -e TAVILY_API_KEYS=<YOUR_API_KEY> -e BRAVE_API_KEYS=<YOUR_API_KEY> -e SEARXNG_BASE_URL=http://localhost:8888 -- /path/to/multiple-search-premium/venv/bin/python /path/to/multiple-search-premium/mcp_server.py
```

### 3.2 Cursor / CLINE

Edit your CLINE MCP settings file:
`~/Library/Application Support/Code/User/globalStorage/saoudrizwan.claude-dev/settings/cline_mcp_settings.json` (Replace `Code` with `Cursor` if using Cursor).

```json
{
  "mcpServers": {
    "multiple-search": {
      "command": "/path/to/multiple-search-premium/venv/bin/python",
      "args": [
        "/path/to/multiple-search-premium/mcp_server.py"
      ],
      "cwd": "/path/to/multiple-search-premium",
      "env": {
        "FIRECRAWL_API_KEYS": "<YOUR_API_KEY>",
        "TAVILY_API_KEYS": "<YOUR_API_KEY>",
        "BRAVE_API_KEYS": "<YOUR_API_KEY>",
        "SEARXNG_BASE_URL": "http://localhost:8888"
      }
    }
  }
}
```

### 3.3 OpenCode

Edit your OpenCode configuration: `~/.config/opencode/config.json`

```json
{
  "mcp": {
    "multiple-search": {
      "type": "local",
      "enabled": true,
      "command": "/path/to/multiple-search-premium/venv/bin/python",
      "args": [
        "/path/to/multiple-search-premium/mcp_server.py"
      ],
      "cwd": "/path/to/multiple-search-premium",
      "env": {
        "FIRECRAWL_API_KEYS": "<YOUR_API_KEY>",
        "TAVILY_API_KEYS": "<YOUR_API_KEY>",
        "BRAVE_API_KEYS": "<YOUR_API_KEY>",
        "SEARXNG_BASE_URL": "http://localhost:8888"
      }
    }
  }
}
```

### 3.4 Claude Desktop

Edit your Claude Desktop configuration: `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "multiple-search": {
      "command": "/path/to/multiple-search-premium/venv/bin/python",
      "args": [
        "/path/to/multiple-search-premium/mcp_server.py"
      ],
      "cwd": "/path/to/multiple-search-premium",
      "env": {
        "FIRECRAWL_API_KEYS": "<YOUR_API_KEY>",
        "TAVILY_API_KEYS": "<YOUR_API_KEY>",
        "BRAVE_API_KEYS": "<YOUR_API_KEY>",
        "SEARXNG_BASE_URL": "http://localhost:8888"
      }
    }
  }
}
```

Restart your client after saving the configuration to ensure the new MCP server is loaded correctly.
