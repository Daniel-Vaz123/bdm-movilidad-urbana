import { Drawer, List, ListItemButton, ListItemIcon, ListItemText, Tooltip, Divider, Box } from "@mui/material";
import { useLocation, useNavigate } from "react-router-dom";
import PropTypes   from "prop-types";
import resolveIcon from "../../utils/resolveIcon";

const DRAWER_WIDTH = 220;
const COLLAPSED    = 60;

const NAV = [
  { label: "Dashboard",  path: "/",        icon: "Dashboard" },
  { label: "Mapa",       path: "/map",      icon: "Map" },
  { label: "Reportes",   path: "/reports",  icon: "TableChart" },
  { label: "Monitor",    path: "/monitor",  icon: "MonitorHeart" },
];

export default function Sidebar({ open }) {
  const location = useLocation();
  const navigate = useNavigate();

  return (
    <Drawer
      variant="permanent"
      sx={{
        width: open ? DRAWER_WIDTH : COLLAPSED,
        flexShrink: 0,
        "& .MuiDrawer-paper": {
          width: open ? DRAWER_WIDTH : COLLAPSED,
          overflowX: "hidden",
          transition: "width .25s ease",
          bgcolor: "#0F172A",
          borderRight: "1px solid #1E293B",
          boxSizing: "border-box",
          pt: "64px",
        },
      }}
    >
      <Divider sx={{ borderColor: "#1E293B" }} />
      <List dense sx={{ mt: 1 }}>
        {NAV.map(({ label, path, icon }) => {
          const Icon    = resolveIcon(icon);
          const active  = location.pathname === path;
          return (
            <Tooltip key={path} title={!open ? label : ""} placement="right">
              <ListItemButton
                onClick={() => navigate(path)}
                selected={active}
                sx={{
                  mx: 1, borderRadius: 2, mb: 0.5,
                  color: active ? "#fff" : "#94A3B8",
                  bgcolor: active ? "#2563EB !important" : "transparent",
                  "&:hover": { bgcolor: "#1E293B" },
                }}
              >
                <ListItemIcon sx={{ minWidth: 36, color: "inherit" }}>
                  <Icon fontSize="small" />
                </ListItemIcon>
                {open && <ListItemText primary={label} primaryTypographyProps={{ fontSize: 14, fontWeight: 600 }} />}
              </ListItemButton>
            </Tooltip>
          );
        })}
      </List>
    </Drawer>
  );
}
Sidebar.propTypes = { open: PropTypes.bool.isRequired };