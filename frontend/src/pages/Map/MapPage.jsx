import { Box, Typography, Card, CardContent, Select, MenuItem, FormControl, InputLabel } from "@mui/material";
import { useState, useEffect } from "react";
import { MapContainer, TileLayer } from "react-leaflet";
import RoutePolyline from "./RoutePolyline";
import StopMarker    from "./StopMarker";
import api           from "../../utils/api";

export default function MapPage() {
  const [routes, setRoutes] = useState([]);
  const [stops,  setStops]  = useState([]);
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    api.get("/routes").then((r) => setRoutes(r.data?.data ?? []));
    api.get("/stops").then((r)  => setStops(r.data?.data  ?? []));
  }, []);

  const visibleRoutes = filter === "all" ? routes : routes.filter((r) => r.id === Number(filter));
  const visibleStops  = filter === "all" ? stops  : stops.filter((s)  => s.id_ruta === Number(filter));

  return (
    <Box sx={{ height: "calc(100vh - 112px)", display: "flex", flexDirection: "column", gap: 2 }}>
      <Box sx={{ display: "flex", alignItems: "center", gap: 2 }}>
        <Typography variant="h5" fontWeight={700} sx={{ flexGrow: 1 }}>
          Mapa Interactivo de Rutas y Paradas
        </Typography>
        <FormControl size="small" sx={{ minWidth: 220 }}>
          <InputLabel>Filtrar ruta</InputLabel>
          <Select value={filter} label="Filtrar ruta" onChange={(e) => setFilter(e.target.value)}>
            <MenuItem value="all">Todas las rutas</MenuItem>
            {routes.map((r) => <MenuItem key={r.id} value={r.id}>{r.nombre}</MenuItem>)}
          </Select>
        </FormControl>
      </Box>
      <Card sx={{ flexGrow: 1, overflow: "hidden", p: 0 }}>
        <CardContent sx={{ p: "0 !important", height: "100%" }}>
          <MapContainer
            center={[19.4326, -99.1332]}
            zoom={11}
            style={{ height: "100%", width: "100%" }}
          >
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            {visibleRoutes.map((r) => (
              <RoutePolyline key={r.id} route={r} stops={stops} />
            ))}
            {visibleStops.map((s) => (
              <StopMarker key={s.id} stop={s} />
            ))}
          </MapContainer>
        </CardContent>
      </Card>
    </Box>
  );
}