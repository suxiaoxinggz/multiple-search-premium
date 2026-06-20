# Multiple Search MCP (FSR v3) 🚀

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python Version](https://img.shields.io/badge/python-3.10%2B-brightgreen)
![MCP Version](https://img.shields.io/badge/MCP-Standard-orange)
![Search Providers](https://img.shields.io/badge/Search%20Providers-10-blue)

[English](#english) | [中文](#chinese)

---

<a name="chinese"></a>
## 🇨🇳 中文介绍

**Multiple Search MCP** 是一个基于 [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) 打造的**全能、多源聚合搜索基础设施**。它将多达 10 款全球顶级的搜索引擎和 AI 抓取工具无缝接入到你的 AI 编码助手（如 Claude Code、Cursor、OpenCode、Cline 等）中，彻底解决 AI 开发过程中信息闭塞、搜索不全、请求超时的痛点！

### 🌟 核心亮点与架构设计

```mermaid
graph TD
    A[User/AI Query] --> B{Intent Classifier}
    B -->|News| C[News Routing]
    B -->|Research| D[Academic Routing]
    B -->|Technical| E[Code/Tech Routing]
    
    C --> F[Tavily, Serper, Brave]
    D --> G[Exa, ParallelAI, Jina]
    E --> H[Exa, Firecrawl, SearXNG]
    
    F --> I((Provider execution))
    G --> I
    H --> I
    
    I --> J[Content Cleaner]
    J --> K[Deep Deduplication]
    K --> L[Multi-factor Reranker]
    L --> M[AI Summarized Output]
```

1. **🔥 10合1 超级搜索矩阵**：
   集成了所有主流搜索能力：`Tavily`, `Exa`, `Firecrawl`, `Serper`, `Brave`, `SerpApi`, `ScrapingDog`, `ParallelAI`, `Jina`，以及本地自托管免 Key 的 **SearXNG**。

2. **🧠 智能动态路由与容灾并发 (KeyPool)**：
   自动识别意图（技术、商业、新闻等）分配最适合的引擎。自带高可用负载均衡：当某引擎并发限流 (429) 或封停 (403) 时，`KeyPool` 机制瞬间无感切流，保障 100% 返回率！超时熔断时间控制在极速 30s 内。

3. **⚡ 首创“厚度优先”深层去重算法**：
   放弃粗暴的 URL 去重，采用“内容深度判定”。若多个引擎抓取相同页面，系统会优先提取 `full_content` 最长、格式最完整的版本（如保留 Jina 渲染的完美 Markdown 全文，剔除其他引擎的贫瘠摘要）。

4. **🤖 原生 AI 综合解答与排序**：
   搭载 4 维重排序引擎（引擎权重 0.4 + 词频覆盖 0.3 + 内容深度 0.15 + 信息增益 0.15），并在结果顶端自动嵌入 AI 直出总结 (`include_answer`)，大幅降低大模型的二次阅读负担。

### 🔌 MCP 工具列表 (5 大能力)

- `search`: 单一引擎精准调优搜索（支持高级语法如 `site:`, `filetype:` 等）
- `search_multi`: 跨引擎并发搜索 + 全局去重，新闻、商品、技术通吃。
- `search_research_agent`: **自动化深度研究 Agent**，可将宏大问题拆解为多子问题，跨域深挖数百篇资料，最终合并为完美的研究报告。
- `list_providers`: 一键诊断并列出当前配置成功的所有搜索源及额度状态。
- `clear_cache`: 实时清理 LRU 缓存树（防旧数据污染）。

### 🛠 安装与使用指南

请参阅完整文档：[INSTALL_github.md](INSTALL_github.md)。

---

<a name="english"></a>
## 🇬🇧 English Introduction

**Multiple Search MCP** is an all-in-one, multi-source aggregated search infrastructure built on the [Model Context Protocol (MCP)](https://modelcontextprotocol.io/). It seamlessly injects 10 of the world's top search engines and AI scraping tools directly into your AI coding assistants (Claude Code, Cursor, OpenCode, Cline, etc.). 

### 🌟 Core Architecture & Highlights

```mermaid
graph TD
    A[User/AI Query] --> B{Intent Classifier}
    B -->|News| C[News Routing]
    B -->|Research| D[Academic Routing]
    B -->|Technical| E[Code/Tech Routing]
    
    C --> F[Tavily, Serper, Brave]
    D --> G[Exa, ParallelAI, Jina]
    E --> H[Exa, Firecrawl, SearXNG]
    
    F --> I((Provider execution))
    G --> I
    H --> I
    
    I --> J[Content Cleaner]
    J --> K[Content-Depth Deduplication]
    K --> L[Multi-factor Reranker]
    L --> M[AI Summarized Output]
```

1. **🔥 10-in-1 Super Search Matrix**:
   Access the full spectrum of the web via: `Tavily`, `Exa`, `Firecrawl`, `Serper`, `Brave`, `SerpApi`, `ScrapingDog`, `ParallelAI`, `Jina`, and the self-hosted **SearXNG**.

2. **🧠 Smart Routing & Fault Tolerance (KeyPool)**:
   It dynamically maps your search intent (news, research, coding) to the most optimal providers. The built-in `KeyPool` load balancer handles rate-limits (429), timeouts, and bans (403/401) seamlessly by rotating keys or falling back to other providers within a strict 30-second circuit breaker limit.

3. **⚡ "Content-Depth" Deduplication**:
   Instead of naively deduplicating by URL, our pipeline compares the *richness* of overlapping results. If both Jina and Firecrawl fetch the same Wikipedia page, the system drops the short snippet and strictly preserves Jina's highly detailed markdown extraction.

4. **🤖 Multi-Factor Reranking & Native AI Answers**:
   Results are scored using a 4-dimensional matrix (Provider Weight + Keyword Match + Content Depth + Diversity Penalty). Furthermore, AI-generated holistic answers are injected at the very top of the payload, heavily reducing the cognitive load on your LLM!

### 🎯 Supported MCP Tools

| Tool | Description |
|------|-------------|
| `search` | Single-provider precision search with operators (`site:`, `filetype:`), domains whitelist/blacklist, etc. |
| `search_multi` | Parallel cross-provider search. Gathers data from 2-4 engines concurrently, deduplicates, and fuses them into one golden list. |
| `search_research_agent` | **Autonomous Research Agent**. Decomposes complex research queries into sub-topics, crawls up to 50 sources, and synthesizes them. |
| `list_providers` | Diagnostic tool to check active providers, features, and capabilities in your current environment. |
| `clear_cache` | Clears the internal LRU cache (TTL 10m) to force fresh requests. |

### 🔍 Supported Search Providers

| Provider | Type | Key Capabilities |
|----------|------|-----------------|
| **Firecrawl** | Web scraper | High-fidelity Markdown extraction |
| **Exa** | Semantic search | Subpages, neural similarity, code snippets |
| **Tavily** | AI search | Native direct answers, fast performance |
| **Serper** | Google Proxy | Organic results, Knowledge graph |
| **Brave** | Independent index | Unbiased privacy index, extreme freshness |
| **SerpApi** | Multi-engine Proxy | Comprehensive Bing/Google emulation |
| **ScrapingDog** | Google Scraper | Sitelinks, robust bypasses |
| **ParallelAI**| Deep Research | Excerpts, objective-based research |
| **Jina** | Web Reader | Perfect markdown generation for LLMs |
| **SearXNG** | Metasearch | *Free/No-Key*, aggregates 70+ engines locally |

### 🛠 Setup & Integration

For the complete guide on configuring API keys and injecting the MCP server into Claude Desktop, Cursor, OpenCode, and others, please read: 
👉 **[INSTALL_github.md](INSTALL_github.md)**

1. Clone this repository.
2. `cp .env.example .env` and insert your API keys.
3. Install dependencies: `pip install -r requirements.txt`.
4. Copy the JSON configuration from `INSTALL_github.md` into your AI Assistant!

---
*License: MIT*
