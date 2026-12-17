import PropTypes from "prop-types";
import { CircleMarker, Popup } from "react-leaflet";

function markerColor(pct) {
  if (pct == null) return "#94A3B8";
  if (pct >= 90)   return "#10B981";
  if (pct >= 70)   return "#F59E0B";
  return "#EF4444";
}

export default function StopMarker({ stop }) {
  const color = markerColor(stop.puntualidad_pct);
  return (
    <CircleMarker
      center={[Number(stop.latitud), Number(stop.longitud)]}
      radius={7}
      pathOptions={{ fillColor: color, color: "#fff", weight: 1.5, fillOpacity: 0.9 }}
    >
      <Popup>
        <strong>{stop.nombre}</strong><br />
        Capacidad: {stop.capacidad_maxima}<br />
        Puntualidad: {stop.puntualidad_pct != null ? `${stop.puntualidad_pct}%` : "—"}<br />
        Lat: {Number(stop.latitud).toFixed(5)}, Lon: {Number(stop.longitud).toFixed(5)}
      </Popup>
    </CircleMarker>
  );
}
StopMarker.propTypes = { stop: PropTypes.object.isRequired };