import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import AppLayout     from "./components/Layout/AppLayout";
import DashboardPage from "./pages/Dashboard/DashboardPage";
import MapPage       from "./pages/Map/MapPage";
import ReportsPage   from "./pages/Reports/ReportsPage";
import MonitorPage   from "./pages/Monitor/MonitorPage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AppLayout />}>
          <Route index          element={<DashboardPage />} />
          <Route path="map"     element={<MapPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="monitor" element={<MonitorPage />} />
          <Route path="*"       element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}