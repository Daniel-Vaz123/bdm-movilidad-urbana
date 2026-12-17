import { AppBar, Toolbar, IconButton, Typography, Box, Tooltip } from "@mui/material";
import { useState, useEffect, useCallback } from "react";
import PropTypes  from "prop-types";
import resolveIcon from "../../utils/resolveIcon";
import StatusDot   from "../shared/StatusDot";

const MenuIcon = resolveIcon("Menu");
const BusIcon  = resolveIcon("DirectionsBus");

export default function TopBar({ onMenuToggle }) {
  const [health, setHealth] = useState({ sql: "unknown", nosql: "unknown" });

  const fetchHealth = useCallback(async () => {
    try {
      const res  = await fetch("/health");
      const data = await res.json();
      setHealth({ sql: data.sql === "connected" ? "connected" : "error",
                  nosql: data.nosql === "connected" ? "connected" : "error" });
    } catch {
      setHealth({ sql: "error", nosql: "error" });
    }
  }, []);

  useEffect(() => {
    fetchHealth();
    const id = setInterval(fetchHealth, 30_000);
    return () => clearInterval(id);
  }, [fetchHealth]);

  return (
    <AppBar
      position="fixed"
      elevation={0}
      sx={{ zIndex: (t) => t.zIndex.drawer + 1,
            bgcolor: "#0F172A", borderBottom: "1px solid #1E293B" }}
    >
      <Toolbar sx={{ gap: 1 }}>
        <IconButton color="inherit" onClick={onMenuToggle} edge="start">
          <MenuIcon />
        </IconButton>
        <BusIcon sx={{ color: "#2563EB", mr: 0.5 }} />
        <Typography variant="h6" sx={{ fontWeight: 700, letterSpacing: -0.5, flexGrow: 1 }}>
          Movilidad Urbana
          <Typography component="span" variant="caption" sx={{ ml: 1, color: "#64748B" }}>
            BDM-1301 · Equipo 08
          </Typography>
        </Typography>
        <Box sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
          <Tooltip title="Estado de servicios">
            <Box sx={{ display: "flex", alignItems: "center", gap: 0.5,
                       bgcolor: "#1E293B", borderRadius: 2, px: 1.5, py: 0.5 }}>
              <StatusDot status={health.sql}   label="SQL" />
              <Typography variant="caption" sx={{ color: "#94A3B8" }}>SQL</Typography>
              <StatusDot status={health.nosql} label="NoSQL" />
              <Typography variant="caption" sx={{ color: "#94A3B8" }}>NoSQL</Typography>
            </Box>
          </Tooltip>
        </Box>
      </Toolbar>
    </AppBar>
  );
}
TopBar.propTypes = { onMenuToggle: PropTypes.func.isRequired };