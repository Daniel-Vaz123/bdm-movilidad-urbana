import PropTypes from "prop-types";
import {
  Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend,
} from "chart.js";
import { Bar } from "react-chartjs-2";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

function colorFor(pct) {
  if (pct == null) return "#94A3B8";
  if (pct >= 90)  return "#10B981";
  if (pct >= 70)  return "#F59E0B";
  return "#EF4444";
}

export default function PuntualidadChart({ routes }) {
  const sorted = [...routes].sort((a, b) => (a.puntualidad_pct ?? 0) - (b.puntualidad_pct ?? 0));
  const data = {
    labels: sorted.map((r) => r.nombre_ruta ?? r.nombre),
    datasets: [{
      label: "Puntualidad %",
      data: sorted.map((r) => r.puntualidad_pct ?? 0),
      backgroundColor: sorted.map((r) => colorFor(r.puntualidad_pct)),
      borderRadius: 4,
    }],
  };
  const opts = {
    indexAxis: "y",
    responsive: true,
    plugins: { legend: { display: false } },
    scales: { x: { min: 0, max: 100, ticks: { callback: (v) => `${v}%` } } },
  };
  return <Bar data={data} options={opts} />;
}
PuntualidadChart.propTypes = { routes: PropTypes.array.isRequired };