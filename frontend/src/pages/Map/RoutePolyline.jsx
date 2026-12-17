import PropTypes from "prop-types";
import { Polyline, Tooltip } from "react-leaflet";

export default function RoutePolyline({ route, stops }) {
  const positions = stops
    .filter((s) => s.id_ruta === route.id)
    .sort((a, b) => a.orden_en_ruta - b.orden_en_ruta)
    .map((s) => [Number(s.latitud), Number(s.longitud)]);

  if (positions.length < 2) return null;
  return (
    <Polyline positions={positions} pathOptions={{ color: route.color_hex, weight: 4, opacity: 0.85 }}>
      <Tooltip sticky>{route.nombre}</Tooltip>
    </Polyline>
  );
}
RoutePolyline.propTypes = { route: PropTypes.object.isRequired, stops: PropTypes.array.isRequired };