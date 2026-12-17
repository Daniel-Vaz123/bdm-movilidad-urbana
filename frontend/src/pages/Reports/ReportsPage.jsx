import { Box, Typography, TextField, Button, Stack, InputAdornment } from "@mui/material";
import { useState, useEffect, useCallback, useDeferredValue } from "react";
import api          from "../../utils/api";
import { downloadCsv } from "../../utils/csvExport";
import MasterDetailTable from "./MasterDetailTable";
import SkeletonLoader    from "../../components/shared/SkeletonLoader";
import resolveIcon  from "../../utils/resolveIcon";

const PrintIcon    = resolveIcon("Print");
const DownloadIcon = resolveIcon("Download");
const SearchIcon   = resolveIcon("Search");

export default function ReportsPage() {
  const [rows,    setRows]    = useState([]);
  const [loading, setLoading] = useState(true);
  const [search,  setSearch]  = useState("");
  const deferred = useDeferredValue(search);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/reports/master-detail");
      setRows(res.data ?? []);
    } catch (e) {
      console.error("Reports fetch error:", e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  // Unique master rows for filtering
  const masters = Array.from(
    new Map(rows.filter((r) => r.m_id_ruta).map((r) => [r.m_id_ruta, r])).values()
  );
  const filtered = deferred
    ? rows.filter((r) => !r.m_nombre_ruta || r.m_nombre_ruta.toLowerCase().includes(deferred.toLowerCase()))
    : rows;

  const handleExport = () => {
    const headers = ["ID Ruta","Nombre","Tipo","Total Arribos","Puntualidad %","Retraso prom. (min)"];
    const csvRows = masters.map((r) => [
      r.m_id_ruta, r.m_nombre_ruta, r.m_tipo_ruta,
      r.m_total_arribos ?? "",
      r.m_puntualidad_pct != null ? Number(r.m_puntualidad_pct).toFixed(1) : "",
      r.m_retraso_prom   != null ? Number(r.m_retraso_prom).toFixed(1)    : "",
    ]);
    const fecha = new Date().toISOString().slice(0, 10);
    downloadCsv(headers, csvRows, `reporte_rutas_${fecha}.csv`);
  };

  return (
    <>
      {/* Print header — hidden on screen, visible on print */}
      <Box className="print-header" sx={{ display: "none" }}>
        <Typography variant="h6">Plataforma Movilidad Urbana — Reporte de Rutas</Typography>
        <Typography variant="body2">Generado: {new Date().toLocaleString("es-MX")}</Typography>
      </Box>

      <Box className="no-print">
        <Box sx={{ display: "flex", alignItems: "center", gap: 2, mb: 2, flexWrap: "wrap" }}>
          <Typography variant="h5" fontWeight={700} sx={{ flexGrow: 1 }}>
            Reportes Maestro / Detalle
          </Typography>
          <Stack direction="row" spacing={1}>
            <Button size="small" variant="outlined" startIcon={<PrintIcon />} onClick={() => window.print()}>
              Imprimir
            </Button>
            <Button size="small" variant="outlined" startIcon={<DownloadIcon />} onClick={handleExport}>
              Exportar CSV
            </Button>
          </Stack>
        </Box>
        <TextField
          size="small" placeholder="Buscar ruta…" value={search}
          onChange={(e) => setSearch(e.target.value)}
          sx={{ mb: 2, maxWidth: 320 }}
          InputProps={{ startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> }}
        />
      </Box>

      {loading ? <SkeletonLoader rows={6} /> : <MasterDetailTable rows={filtered} />}

      {/* Print styles injected as a style tag */}
      <style>{`
        @media print {
          .no-print { display: none !important; }
          .print-header { display: block !important; margin-bottom: 16px; }
          nav, header, aside { display: none !important; }
          body { background: #fff !important; }
        }
      `}</style>
    </>
  );
}