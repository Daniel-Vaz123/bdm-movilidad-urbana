import { Table, TableHead, TableBody, TableRow, TableCell, IconButton, Collapse, Box, Typography, Chip } from "@mui/material";
import { useState } from "react";
import PropTypes    from "prop-types";
import resolveIcon  from "../../utils/resolveIcon";

const ExpandMore = resolveIcon("ExpandMore");
const ExpandLess = resolveIcon("ExpandLess");

function severityColor(s) {
  if (s === "critica") return "error";
  if (s === "alta")    return "warning";
  return "default";
}

function MasterRow({ masterRow, detail }) {
  const [open, setOpen] = useState(false);

  return (
    <>
      <TableRow hover sx={{ "& > td": { borderBottom: open ? "none" : undefined } }}>
        <TableCell>
          <IconButton size="small" onClick={() => setOpen((v) => !v)}>
            {open ? <ExpandLess fontSize="small" /> : <ExpandMore fontSize="small" />}
          </IconButton>
        </TableCell>
        <TableCell sx={{ fontWeight: 600 }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <Box sx={{ width: 10, height: 10, borderRadius: "50%", bgcolor: masterRow.m_color_hex ?? "#94A3B8" }} />
            {masterRow.m_nombre_ruta}
          </Box>
        </TableCell>
        <TableCell>{masterRow.m_tipo_ruta}</TableCell>
        <TableCell align="right">{masterRow.m_total_arribos ?? "—"}</TableCell>
        <TableCell align="right">
          {masterRow.m_puntualidad_pct != null ? `${Number(masterRow.m_puntualidad_pct).toFixed(1)}%` : "—"}
        </TableCell>
        <TableCell align="right">
          {masterRow.m_retraso_prom != null ? `${Number(masterRow.m_retraso_prom).toFixed(1)} min` : "—"}
        </TableCell>
      </TableRow>
      <TableRow>
        <TableCell colSpan={6} sx={{ p: 0 }}>
          <Collapse in={open} unmountOnExit>
            <Box sx={{ p: 2, bgcolor: "#F8FAFC" }}>
              <Typography variant="subtitle2" fontWeight={700} gutterBottom>Paradas</Typography>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Nombre</TableCell>
                    <TableCell>Orden</TableCell>
                    <TableCell>Lat</TableCell>
                    <TableCell>Lon</TableCell>
                    <TableCell>Arribo prog.</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {detail.filter((d) => d.d_tipo === "parada").map((d, i) => (
                    <TableRow key={i}>
                      <TableCell>{d.d_nombre}</TableCell>
                      <TableCell>{d.d_orden}</TableCell>
                      <TableCell>{d.d_latitud != null ? Number(d.d_latitud).toFixed(5) : "—"}</TableCell>
                      <TableCell>{d.d_longitud != null ? Number(d.d_longitud).toFixed(5) : "—"}</TableCell>
                      <TableCell>{d.d_hora_arribo ?? "—"}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              {detail.some((d) => d.d_tipo === "incidencia") && (
                <>
                  <Typography variant="subtitle2" fontWeight={700} sx={{ mt: 2 }} gutterBottom>Últimas incidencias</Typography>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>Parada</TableCell>
                        <TableCell>Tipo</TableCell>
                        <TableCell>Severidad</TableCell>
                        <TableCell>Descripción</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {detail.filter((d) => d.d_tipo === "incidencia").map((d, i) => (
                        <TableRow key={i}>
                          <TableCell>{d.d_nombre}</TableCell>
                          <TableCell>{d.d_severidad}</TableCell>
                          <TableCell><Chip label={d.d_severidad} size="small" color={severityColor(d.d_severidad)} /></TableCell>
                          <TableCell>{d.d_descripcion}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </>
              )}
            </Box>
          </Collapse>
        </TableCell>
      </TableRow>
    </>
  );
}
MasterRow.propTypes = { masterRow: PropTypes.object.isRequired, detail: PropTypes.array.isRequired };

export default function MasterDetailTable({ rows }) {
  // Group rows by route
  const masterMap = {};
  rows.forEach((r) => {
    const key = r.m_id_ruta;
    if (!masterMap[key]) masterMap[key] = { master: r, detail: [] };
    if (r.d_tipo) masterMap[key].detail.push(r);
  });
  const groups = Object.values(masterMap);

  return (
    <Box sx={{ overflowX: "auto" }}>
      <Table size="small" className="print-table">
        <TableHead>
          <TableRow sx={{ bgcolor: "#F1F5F9" }}>
            <TableCell width={40} />
            <TableCell sx={{ fontWeight: 700 }}>Ruta</TableCell>
            <TableCell sx={{ fontWeight: 700 }}>Tipo</TableCell>
            <TableCell align="right" sx={{ fontWeight: 700 }}>Arribos</TableCell>
            <TableCell align="right" sx={{ fontWeight: 700 }}>Puntualidad</TableCell>
            <TableCell align="right" sx={{ fontWeight: 700 }}>Retraso prom.</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {groups.map(({ master, detail }) => (
            <MasterRow key={master.m_id_ruta} masterRow={master} detail={detail} />
          ))}
        </TableBody>
      </Table>
    </Box>
  );
}
MasterDetailTable.propTypes = { rows: PropTypes.array.isRequired };