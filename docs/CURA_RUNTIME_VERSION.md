# Confirming the connected Cura version

The bridge reports the running Cura version, process ID and executable path. MCP initialization reports the actual version and whether it matches the requested major/minor version. `cura_status` includes the same check.

`CURA_MCP_CURA_VERSION` defaults to `5.14`. Setting it to `5.13` intentionally selects that profile and expected runtime. A folder name alone is not proof of the running version. Before a Cura command, the client checks the authenticated live status and refuses a missing or mismatched version. Status remains readable for diagnosis. Direct printer API operations are independent of this check.

Update both the Cura plugin and Node server; restart Cura and reconnect the MCP client after installation. With multiple Cura processes, inspect the reported PID and executable and close the unintended instance. Only one process can own the loopback listener.

Live verification: Windows and macOS Cura 5.14.0 report their actual version and PID. The macOS test also rejected a deliberately mismatched expected version. A failed engine can report Done without usable G-code: verify estimates/toolpath availability before export or upload. Updated live 5.13 checks remain pending.
