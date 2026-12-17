import { Box, Typography, Grid, Button, Table, TableHead, TableBody, TableRow, TableCell, TablePagination, IconButton, Chip, Dialog, DialogTitle, DialogContent, DialogActions, Snackbar, Alert, Card, CardContent, CircularProgress } from "@mui/material";
import { useState, useEffect, useCallback } from "react";
import api          from "../../utils/api";
import resolveIcon  from "../../utils/resolveIcon";
import IncidentForm from "./IncidentForm";
import EtlMetadataPanel from "./EtlMetadataPanel";

const AddIcon    = resolveIcon("Add");
const EditIcon   = resolveIcon("Edit");
const DeleteIcon = resolveIcon("Delete");
const RefreshIcon = resolveIcon("Refresh");
const PlayIcon   = resolveIcon("PlayArrow");

function sevColor(s) {
  if (s === "critica") return "error";
  if (s === "alta")    return "warning";
  if (s === "media")   return "info";
  return "default";
}

export default function MonitorPage() {
  const [incidents,  setIncidents]  = useState([]);
  const [total,      setTotal]      = useState(0);
  const [page,       setPage]       = useState(0);
  const [pageSize]                   = useState(10);
  const [routes,     setRoutes]     = useState([]);
  const [stops,      setStops]      = useState([]);
  const [etlStatus,  setEtlStatus]  = useState(null);
  const [formOpen,   setFormOpen]   = useState(false);
  const [editTarget, setEditTarget] = useState(null);
  const [delTarget,  setDelTarget]  = useState(null);
  const [etlRunning, setEtlRunning] = useState(false);
  const [snack,      setSnack]      = useState({ open: false, msg: "", sev: "success" });

  const toast = (msg, sev = "success") => setSnack({ open: true, msg, sev });

  const fetchIncidents = useCallback(async () => {
    const res = await api.get("/incidents", { params: { page: page + 1, page_size: pageSize } });
    setIncidents(res.data?.data ?? []);
    setTotal(res.data?.total ?? 0);
  }, [page, pageSize]);

  const fetchEtl = useCallback(async () => {
    const res = await api.get("/etl/status");
    setEtlStatus(res.data?.estado === "sin_ejecuciones" ? null : res.data);
  }, []);

  useEffect(() => {
    api.get("/routes").then((r) => setRoutes(r.data?.data ?? []));
    api.get("/stops").then((r)  => setStops(r.data?.data  ?? []));
    fetchEtl();
  }, [fetchEtl]);

  useEffect(() => { fetchIncidents(); }, [fetchIncidents]);

  const handleSaved = async () => {
    setFormOpen(false);
    setEditTarget(null);
    await fetchIncidents();
    toast(editTarget ? "Incidencia actualizada." : "Incidencia creada.");
  };

  const handleDelete = async () => {
    try {
      await api.delete(`/incidents/${delTarget.id}`);
      setDelTarget(null);
      await fetchIncidents();
      toast("Incidencia eliminada.");
    } catch (e) {
      toast(`Error: ${e.message}`, "error");
    }
  };

  const handleRunEtl = async () => {
    setEtlRunning(true);
    try {
      await api.post("/etl/run");
      toast("ETL iniciado — refrescando estado en 5 s…");
      setTimeout(fetchEtl, 5000);
    } catch (e) {
      toast(`Error ETL: ${e.message}`, "error");
    } finally {
      setEtlRunning(false);
    }
  };

  return (
    <Box>
      <Typography variant="h5" fontWeight={700} sx={{ mb: 3 }}>
        Monitor de Datos e Incidencias
      </Typography>
      <Grid container spacing={3}>
        {/* Left: incidents table */}
        <Grid item xs={12} lg={8}>
          <Card>
            <CardContent>
              <Box sx={{ display: "flex", justifyContent: "space-between", mb: 2 }}>
                <Typography variant="subtitle1" fontWeight={700}>Incidencias activas</Typography>
                <Box sx={{ display: "flex", gap: 1 }}>
                  <Button size="small" variant="outlined" startIcon={<RefreshIcon />} onClick={fetchIncidents}>
                    Refrescar
                  </Button>
                  <Button size="small" variant="contained" startIcon={<AddIcon />}
                    onClick={() => { setEditTarget(null); setFormOpen(true); }}>
                    Nueva
                  </Button>
                </Box>
              </Box>
              <Table size="small">
                <TableHead>
                  <TableRow sx={{ bgcolor: "#F1F5F9" }}>
                    <TableCell sx={{ fontWeight: 700 }}>Ruta</TableCell>
                    <TableCell sx={{ fontWeight: 700 }}>Tipo</TableCell>
                    <TableCell sx={{ fontWeight: 700 }}>Severidad</TableCell>
                    <TableCell sx={{ fontWeight: 700 }}>Descripción</TableCell>
                    <TableCell sx={{ fontWeight: 700 }}>Fecha</TableCell>
                    <TableCell sx={{ fontWeight: 700, width: 90 }}>Acciones</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {incidents.map((inc) => (
                    <TableRow key={inc.id} hover>
                      <TableCell>{routes.find((r) => r.id === inc.id_ruta)?.nombre ?? inc.id_ruta}</TableCell>
                      <TableCell>{inc.tipo}</TableCell>
                      <TableCell><Chip label={inc.severidad} size="small" color={sevColor(inc.severidad)} /></TableCell>
                      <TableCell sx={{ maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {inc.descripcion}
                      </TableCell>
                      <TableCell sx={{ whiteSpace: "nowrap" }}>
                        {new Date(inc.created_at).toLocaleDateString("es-MX")}
                      </TableCell>
                      <TableCell>
                        <IconButton size="small" onClick={() => { setEditTarget(inc); setFormOpen(true); }}>
                          <EditIcon fontSize="small" />
                        </IconButton>
                        <IconButton size="small" color="error" onClick={() => setDelTarget(inc)}>
                          <DeleteIcon fontSize="small" />
                        </IconButton>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <TablePagination
                component="div" count={total} page={page} rowsPerPage={pageSize}
                onPageChange={(_, p) => setPage(p)} rowsPerPageOptions={[pageSize]}
              />
            </CardContent>
          </Card>
        </Grid>

        {/* Right: ETL panel */}
        <Grid item xs={12} lg={4}>
          <EtlMetadataPanel status={etlStatus} />
          <Box sx={{ mt: 2 }}>
            <Button
              fullWidth variant="contained" color="success"
              startIcon={etlRunning ? <CircularProgress size={16} color="inherit" /> : <PlayIcon />}
              onClick={handleRunEtl} disabled={etlRunning}
            >
              {etlRunning ? "Ejecutando ETL…" : "Ejecutar ETL"}
            </Button>
          </Box>
        </Grid>
      </Grid>

      {/* Forms & Dialogs */}
      <IncidentForm
        open={formOpen}
        onClose={() => { setFormOpen(false); setEditTarget(null); }}
        onSaved={handleSaved}
        initial={editTarget}
        routes={routes}
        stops={stops}
      />
      <Dialog open={Boolean(delTarget)} onClose={() => setDelTarget(null)}>
        <DialogTitle>Confirmar eliminación</DialogTitle>
        <DialogContent>
          <Typography>
            ¿Eliminar la incidencia <strong>{delTarget?.tipo}</strong>?
            Esta acción hace un soft-delete y queda en la auditoría.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDelTarget(null)}>Cancelar</Button>
          <Button color="error" variant="contained" onClick={handleDelete}>Eliminar</Button>
        </DialogActions>
      </Dialog>

      <Snackbar open={snack.open} autoHideDuration={4000} onClose={() => setSnack((s) => ({ ...s, open: false }))}>
        <Alert severity={snack.sev} onClose={() => setSnack((s) => ({ ...s, open: false }))}>{snack.msg}</Alert>
      </Snackbar>
    </Box>
  );
}