import { Box, Card, CardContent, Typography, Chip } from "@mui/material";
import PropTypes  from "prop-types";

export default function EtlMetadataPanel({ status }) {
  if (!status || status.estado === "sin_ejecuciones") {
    return (
      <Card>
        <CardContent>
          <Typography variant="subtitle1" fontWeight={700}>Estado del ETL</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            Sin ejecuciones registradas.
          </Typography>
        </CardContent>
      </Card>
    );
  }
  const ok = status.estado === "completado";
  const fields = [
    ["Estado",         <Chip key="e" label={status.estado} size="small" color={ok ? "success" : "error"} />],
    ["Inicio",         status.inicio ? new Date(status.inicio).toLocaleString("es-MX") : "—"],
    ["Fin",            status.fin    ? new Date(status.fin).toLocaleString("es-MX")    : "—"],
    ["Extraídos",      status.registros_extraidos],
    ["Limpios",        status.registros_limpios],
    ["Cargados SQL",   status.registros_cargados_sql],
    ["Cargados NoSQL", status.registros_cargados_nosql],
  ];
  return (
    <Card>
      <CardContent>
        <Typography variant="subtitle1" fontWeight={700} gutterBottom>Estado del ETL</Typography>
        <Box sx={{ display: "grid", gridTemplateColumns: "auto 1fr", rowGap: 0.75, columnGap: 2 }}>
          {fields.map(([k, v]) => (
            [
              <Typography key={`k-${k}`} variant="caption" color="text.secondary" sx={{ alignSelf: "center" }}>{k}</Typography>,
              <Box key={`v-${k}`} sx={{ alignSelf: "center" }}>{typeof v === "object" ? v : <Typography variant="body2" fontWeight={600}>{v ?? "—"}</Typography>}</Box>
            ]
          ))}
        </Box>
        {status.error && (
          <Typography variant="caption" color="error" sx={{ mt: 1, display: "block" }}>{status.error}</Typography>
        )}
      </CardContent>
    </Card>
  );
}
EtlMetadataPanel.propTypes = { status: PropTypes.object };