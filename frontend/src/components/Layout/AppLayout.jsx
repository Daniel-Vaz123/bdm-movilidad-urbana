import { Box } from "@mui/material";
import { useState } from "react";
import { Outlet } from "react-router-dom";
import TopBar  from "./TopBar";
import Sidebar from "./Sidebar";

export default function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  return (
    <Box sx={{ display: "flex", minHeight: "100vh", bgcolor: "background.default" }}>
      <TopBar onMenuToggle={() => setSidebarOpen((v) => !v)} />
      <Sidebar open={sidebarOpen} />
      <Box component="main" sx={{ flexGrow: 1, p: 3, mt: "64px", minWidth: 0 }}>
        <Outlet />
      </Box>
    </Box>
  );
}