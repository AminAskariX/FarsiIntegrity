"""Actual official SDK stdio interoperability check."""
import asyncio
from datetime import timedelta
import importlib.metadata
import json
import os
from pathlib import Path
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"target"/"debug"/("farsiintegrity.exe" if os.name=="nt" else "farsiintegrity")
SDK_VERSION="1.29.0"

def require(ok):
    if not ok:
        raise AssertionError("MCP interoperability contract failed")

async def check():
    require(importlib.metadata.version("mcp")==SDK_VERSION and BINARY.is_file())
    params=StdioServerParameters(command=sys.executable,args=[str(ROOT/"scripts"/"fi_mcp.py"),"--binary",str(BINARY)])
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write,read_timeout_seconds=timedelta(seconds=30)) as session:
            init=await session.initialize()
            require(init.protocolVersion=="2025-11-25")
            require(init.serverInfo.name=="FarsiIntegrity")
            await session.send_ping()
            tools=(await session.list_tools()).tools
            require({t.name for t in tools}=={"audit_text","audit_csv","audit_jsonl","candidates_csv"})
            require(all(t.annotations is not None and t.annotations.readOnlyHint is True and t.annotations.destructiveHint is False for t in tools))
            for name,args,code in [
                ("audit_text",{"source":"علي-private"},"unicode.arabic-letter"),
                ("audit_csv",{"source":"1.25\n","policies":["toman"]},"schema.money"),
                ("audit_jsonl",{"source":'{"ك":"safe"}\n'},"unicode.arabic-letter")]:
                result=await session.call_tool(name,args)
                require(not result.isError and len(result.content)==1 and result.content[0].type=="text")
                raw=result.content[0].text
                require("private" not in raw)
                value=json.loads(raw)
                require(value["operation"]==name and value["schema_version"]==1 and value["read_only"] is True and value["exit_code"]==1)
                require(len(value["findings"])==1 and value["findings"][0]["code"]==code)
            candidates=await session.call_tool("candidates_csv",{"source":"علي,۰۰۱\nعلی,001\nعلی,1\n","columns":[1,2]})
            require(not candidates.isError and json.loads(candidates.content[0].text)["groups"]==[[1,2]])
            clean=await session.call_tool("audit_text",{"source":"علی"})
            require(not clean.isError and json.loads(clean.content[0].text)["exit_code"]==0)
            rejected=await session.call_tool("audit_jsonl",{"source":"private invalid JSON"})
            require(rejected.isError is True and "private" not in rejected.content[0].text)
            print("Official MCP SDK "+SDK_VERSION+": protocol, tools, four Rust operations and redacted rejection verified.")

if __name__=="__main__":
    asyncio.run(check())
