# **Observability Agent**

Welcome to the **Observability Agent** repository. This project serves as a comprehensive guide and reference architecture for building, deploying, and monitoring secure AI agents on Google Cloud.

Whether you are using the **Agent Development Kit (ADK)**, **LangGraph**, or the **Agent-to-Agent (A2A)** protocol, this repo provides the patterns you need for production-grade safety and observability.

## **🚀 Getting Started: Safety First**

Before deploying any agent, you must set up your safety layer. **Model Armor** acts as a "firewall" for your LLM, screening both user prompts and model responses for malicious content, prompt injections, and sensitive data.

1. **Start Here:** Go to model-armor/README.md.  
2. Follow the instructions to create a **Model Armor template**.  
3. **Note down** your template name, project ID, and location—you will need these for every agent deployment.

## **🤖 Choose Your Agent Architecture**

Once your safety template is ready, choose the agent implementation that best fits your technical requirements. All three variants below implement the same **"Travel Advisory"** use case with tools for weather, safety levels, and currency exchange.

| Component | Architecture | Best For... |
| :---- | :---- | :---- |
| **travel_agent_adk** | Google ADK | Native Vertex AI Agent Engine deployment with minimal boilerplate. |
| **travel_agent_langgraph** | LangGraph \+ ADK | Complex, stateful agents that require fine-grained control over the reasoning graph. |
| **CloudRun-A2A-TravelAgent** | Cloud Run \+ A2A | Integrating with Gemini Enterprise or third-party A2A-compliant clients. |

## **📊 Monitoring & Observability**

As you launch your agents, use this section as a reference for maintaining visibility into your system.

### **1\. Model Armor Logs (Security Events)**

Every time a user prompt or model response is blocked, a log entry is generated in **Cloud Logging**.

* **Search Filter:** `textPayload:"[ModelArmorGuard]"`  
* **What to look for:** Look for `BLOCKED` status and the filters list (e.g., pi\_and\_jailbreak, rai, sdp) to understand what kind of attacks or violations are occurring.

### **2\. Vertex AI Agent Engine Traces**

For the ADK and LangGraph variants, telemetry is sent via OpenTelemetry (OTLP) to **Google Cloud Trace**.

* **Trace Dashboard:** Navigate to Vertex AI \> Agent Engine \> \[Your Agent\] \> Monitoring.  
* **Key Metrics:**  
  * **Latency:** Monitor the "Model Latency" to see how long Gemini takes to respond.  
  * **Token Usage:** Keep an eye on input/output tokens for cost management.  
  * **Tool Traces:** Verify that your tools (get\_weather, etc.) are being called correctly and returning valid data.

### **3\. Error Tracking**

Check **Cloud Logging** for any Python exceptions. The agents are configured to log detailed tracebacks if a tool fails or if the Model Armor API is unreachable.

## **📂 Repository Structure**
```.
├── model-armor/                # Safety template setup (Start here!)

├── travel_agent_adk/           # Pure ADK implementation

├── travel_agent_langgraph/     # LangGraph implementation with ADK wrapper

├── CloudRun-A2A-TravelAgent/   # Cloud Run / A2A implementation

├── .env.example                # Global environment variable template

└── pyproject.toml              # Linting and formatting config
```