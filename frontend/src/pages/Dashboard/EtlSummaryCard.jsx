import { Card, CardContent, Typography, Button, CircularProgress, Box, Snackbar, Alert } from "@mui/material";
import { useState } from "react";
import PropTypes   from "prop-types";
import api         from "../../utils/api";
import resolveIcon from "../../utils/resolveIcon";

const PlayIcon = resolveIcon("PlayArrow");

export default function EtlSummaryCard({ status, onRefresh }) {
  const [running, setRunning]     = useState(false);
  const [snack, setSnack]         = useState({ open: false, msg: "", sev: "success" });

  const handleRun = async () => {
    setRunning(true);
    try {
      await api.post("/etl/run");
      setSnack({ open: true, msg: "ETL iniciado — refresca en unos segundos.", sev: "success" });
      setTimeout(onRefresh, 4000);
    } catch (e) {
      setSnack({ open: true, msg: `Error: ${e.message}`, sev: "error" });
    } finally {
      setRunning(false);
    }
  };

  return (
    <>
      <Card>
        <CardContent>
          <Typography variant="subtitle1" fontWeight={700} gutterBottom>
            Pipeline ETL
          </Typography>
          {status ? (
            <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 0.5, mb: 2 }}>
              {[
                ["Estado",        status.estado],
                ["Inicio",        status.inicio ? new Date(status.inicio).toLocaleString() : "—"],
                ["Fin",           status.fin    ? new Date(status.fin).toLocaleString()    : "—"],
                ["Extraídos",     status.registros_extraidos],
                ["Limpios",       status.registros_limpios],
                ["Cargados SQL",  status.registros_cargados_sql],
                ["Cargados NoSQL", status.registros_cargados_nosql],
              ].map(([k, v]) => (
                <Box key={k}>
                  <Typography variant="caption" color="text.secondary">{k}</Typography>
                  <Typography variant="body2" fontWeight={600}>{v ?? "—"}</Typography>
                </Box>
              ))}
            </Box>
          ) : (
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Sin ejecuciones previas.
            </Typography>
          )}
          <Button
            variant="contained" size="small" startIcon={running ? <CircularProgress size={14} color="inherit" /> : <PlayIcon />}
            onClick={handleRun} disabled={running}
          >
            {running ? "Ejecutando…" : "Ejecutar ETL"}
          </Button>
        </CardContent>
      </Card>
      <Snackbar open={snack.open} autoHideDuration={4000} onClose={() => setSnack((s) => ({ ...s, open: false }))}>
        <Alert severity={snack.sev} onClose={() => setSnack((s) => ({ ...s, open: false }))}>{snack.msg}</Alert>
      </Snackbar>
    </>
  );
}
EtlSummaryCard.propTypes = { status: PropTypes.object, onRefresh: PropTypes.func.isRequired };