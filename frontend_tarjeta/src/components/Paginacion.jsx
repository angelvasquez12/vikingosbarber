const POR_PAGINA = 20; // igual que PAGE_SIZE en settings.py de Django

// Botones Anterior / Siguiente para cualquier listado paginado
export default function Paginacion({ pagina, total, nombre, onCambiar }) {
  const totalPaginas = Math.max(1, Math.ceil(total / POR_PAGINA));

  return (
    <div className="paginacion">
      <button className="enlace" disabled={pagina <= 1} onClick={() => onCambiar(pagina - 1)}>
        ← Anterior
      </button>
      <span>Página {pagina} de {totalPaginas} · {total} {nombre}</span>
      <button className="enlace" disabled={pagina >= totalPaginas} onClick={() => onCambiar(pagina + 1)}>
        Siguiente →
      </button>
    </div>
  );
}
