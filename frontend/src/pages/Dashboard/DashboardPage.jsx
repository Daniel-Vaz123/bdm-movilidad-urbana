import { Grid, Typography, Card, CardContent, Box } from "@mui/material";
import { useState, useEffect, useCallback } from "react";
import api         from "../../utils/api";
import KpiCard     from "../../components/shared/KpiCard";
import SkeletonLoader from "../../components/shared/SkeletonLoader";
import DemandChart    from "./DemandChart";
import PuntualidadChart from "./PuntualidadChart";
import EtlSummaryCard from "./EtlSummaryCard";
import resolveIcon from "../../utils/resolveIcon";

const RouteIcon  = resolveIcon("Route");
const PeopleIcon = resolveIcon("People");
const WarnIcon   = resolveIcon("WarningAmber");
const TimeIcon   = resolveIcon("AccessTime");
const BusIcon    = resolveIcon("DirectionsBus");

export default function DashboardPage() {
  const [kpis,   setKpis]   = useState(null);
  const [demand, setDemand] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [etl,    setEtl]    = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    try {
      const [kpiRes, demRes, rteRes, etlRes] = await Promise.all([
        api.get("/dashboard/kpis"),
        api.get("/dashboard/demand"),
        api.get("/routes"),
        api.get("/etl/status"),
      ]);
      setKpis(kpiRes.data);
      setDemand(demRes.data);
      setRoutes(rteRes.data?.data ?? []);
      setEtl(etlRes.data?.estado === "sin_ejecuciones" ? null : etlRes.data);
    } catch (e) {
      console.error("Dashboard fetch error:", e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  const fmt = (v, dec = 0) =>
    v == null ? "—" : typeof v === "number" ? v.toLocaleString("es-MX", { maximumFractionDigits: dec }) : v;

  return (
    <Box>
      <Typography variant="h5" fontWeight={700} sx={{ mb: 3 }}>
        Dashboard Ejecutivo
      </Typography>

      {/* KPI Cards */}
      <Grid container spacing={2} sx={{ mb: 3 }}>
        {[
          { label: "Puntualidad Global",   value: fmt(kpis?.puntualidad_global, 1) + (kpis ? "%" : ""), icon: TimeIcon,   color: "#10B981" },
          { label: "Total Arribos",        value: fmt(kpis?.total_arribos),                              icon: BusIcon,    color: "#2563EB" },
          { label: "Rutas Activas",        value: fmt(kpis?.rutas_activas),                              icon: RouteIcon,  color: "#06B6D4" },
          { label: "Incidencias Abiertas", value: fmt(kpis?.incidencias_abiertas),                       icon: WarnIcon,   color: "#EF4444" },
          { label: "Pasajeros Hoy",        value: fmt(kpis?.pasajeros_hoy),                              icon: PeopleIcon, color: "#F59E0B" },
        ].map((k) => (
          <Grid item xs={12} sm={6} md={4} lg={2.4} key={k.label}>
            <KpiCard {...k} loading={loading} />
          </Grid>
        ))}
      </Grid>

      {/* Charts */}
      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="subtitle1" fontWeight={700} gutterBottom>
                Demanda por franja horaria
              </Typography>
              {loading ? <SkeletonLoader rows={5} /> : <DemandChart rows={demand} />}
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="subtitle1" fontWeight={700} gutterBottom>
                Puntualidad por ruta
              </Typography>
              {loading ? <SkeletonLoader rows={5} /> : <PuntualidadChart routes={routes} />}
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* ETL summary */}
      <Grid container spacing={2}>
        <Grid item xs={12} md={5}>
          <EtlSummaryCard status={etl} onRefresh={fetchAll} />
        </Grid>
      </Grid>
    </Box>
  );
}