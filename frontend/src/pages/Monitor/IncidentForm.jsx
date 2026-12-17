import { Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField, Select, MenuItem, FormControl, InputLabel, Stack, CircularProgress } from "@mui/material";
import { useState, useEffect } from "react";
import PropTypes    from "prop-types";
import api          from "../../utils/api";

const EMPTY = { id_ruta: "", id_parada: "", tipo: "", descripcion: "", severidad: "baja" };

export default function IncidentForm({ open, onClose, onSaved, initial, routes, stops }) {
  const [form,    setForm]    = useState(EMPTY);
  const [saving,  setSaving]  = useState(false);

  useEffect(() => {
    setForm(initial ? { ...EMPTY, ...initial } : EMPTY);
  }, [initial, open]);

  const routeStops = stops.filter((s) => s.id_ruta === Number(form.id_ruta));
  const isEdit = Boolean(initial?.id);

  const handleChange = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const handleSubmit = async () => {
    setSaving(true);
    try {
      const payload = {
        id_ruta:     Number(form.id_ruta),
        id_parada:   form.id_parada ? Number(form.id_parada) : null,
        tipo:        form.tipo,
        descripcion: form.descripcion,
        severidad:   form.severidad,
      };
      if (isEdit) {
        await api.put(`/incidents/${initial.id}`, payload);
      } else {
        await api.post("/incidents", payload);
      }
      onSaved();
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>{isEdit ? "Editar incidencia" : "Nueva incidencia"}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <FormControl fullWidth size="small" required>
            <InputLabel>Ruta</InputLabel>
            <Select value={form.id_ruta} label="Ruta" onChange={handleChange("id_ruta")}>
              {routes.map((r) => <MenuItem key={r.id} value={r.id}>{r.nombre}</MenuItem>)}
            </Select>
          </FormControl>
          <FormControl fullWidth size="small">
            <InputLabel>Parada (opcional)</InputLabel>
            <Select value={form.id_parada} label="Parada (opcional)" onChange={handleChange("id_parada")}>
              <MenuItem value="">Ruta completa</MenuItem>
              {routeStops.map((s) => <MenuItem key={s.id} value={s.id}>{s.nombre}</MenuItem>)}
            </Select>
          </FormControl>
          <TextField label="Tipo" size="small" required value={form.tipo} onChange={handleChange("tipo")} />
          <TextField label="Descripción" size="small" multiline rows={2} value={form.descripcion} onChange={handleChange("descripcion")} />
          <FormControl fullWidth size="small" required>
            <InputLabel>Severidad</InputLabel>
            <Select value={form.severidad} label="Severidad" onChange={handleChange("severidad")}>
              {["baja","media","alta","critica"].map((s) => <MenuItem key={s} value={s}>{s}</MenuItem>)}
            </Select>
          </FormControl>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancelar</Button>
        <Button
          variant="contained"
          onClick={handleSubmit}
          disabled={saving || !form.id_ruta || !form.tipo || !form.severidad}
          startIcon={saving ? <CircularProgress size={14} color="inherit" /> : null}
        >
          {saving ? "Guardando…" : isEdit ? "Actualizar" : "Crear"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
IncidentForm.propTypes = {
  open:    PropTypes.bool.isRequired,
  onClose: PropTypes.func.isRequired,
  onSaved: PropTypes.func.isRequired,
  initial: PropTypes.object,
  routes:  PropTypes.array.isRequired,
  stops:   PropTypes.array.isRequired,
};
IncidentForm.defaultProps = { initial: null };