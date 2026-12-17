/**
 * Download data as a UTF-8 BOM CSV file.
 * The BOM (\uFEFF) makes Excel recognise accented characters correctly.
 *
 * @param {string[]}   headers  - Column labels
 * @param {string[][]} rows     - 2-D array of string values
 * @param {string}     filename - Desired file name (e.g. "reporte.csv")
 */
export function downloadCsv(headers, rows, filename = "export.csv") {
  const BOM  = "\uFEFF";
  const sep  = ",";
  const escape = (v) => {
    const s = String(v ?? "");
    return s.includes(sep) || s.includes('"') || s.includes("\n")
      ? `"${s.replace(/"/g, '""')}"`
      : s;
  };
  const lines = [
    headers.map(escape).join(sep),
    ...rows.map((r) => r.map(escape).join(sep)),
  ];
  const blob = new Blob([BOM + lines.join("\r\n")], { type: "text/csv;charset=utf-8;" });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement("a");
  a.href     = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}