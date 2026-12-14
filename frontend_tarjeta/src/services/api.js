// Base de todos los servicios: habla con la API interna de Django (/api/v0/).
// Cada petición lleva el token JWT en el encabezado: Authorization: Bearer <access>

export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v0";

// ---------------------------------------------------------------------------
// Tokens JWT
// Se guardan en sessionStorage: se borran solos al cerrar la pestaña.
// ---------------------------------------------------------------------------
export const tokens = {
  access: () => sessionStorage.getItem("access"),
  refresh: () => sessionStorage.getItem("refresh"),
  guardar(access, refresh) {
    sessionStorage.setItem("access", access);
    if (refresh) sessionStorage.setItem("refresh", refresh);
  },
  borrar() {
    sessionStorage.removeItem("access");
    sessionStorage.removeItem("refresh");
  },
};

// App.jsx registra aquí qué hacer cuando la sesión expira (volver al login)
let avisarSesionExpirada = () => {};
export function alExpirarSesion(funcion) {
  avisarSesionExpirada = funcion;
}

// Error con el código HTTP y el JSON que respondió Django
export function errorDeApi(status, datos) {
  const error = new Error("La API respondió con un error");
  error.status = status;
  error.datos = datos;
  return error;
}

// ---------------------------------------------------------------------------
// Renovar el token "access" usando el "refresh" (POST /auth/refresh/)
// Si varias peticiones vencen a la vez, todas esperan la misma renovación.
// ---------------------------------------------------------------------------
let renovando = null;
function renovarToken() {
  if (!renovando) {
    renovando = fetch(`${API_URL}/auth/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh: tokens.refresh() }),
    })
      .then(async (respuesta) => {
        if (!respuesta.ok) throw errorDeApi(401, { detail: "Tu sesión expiró." });
        const datos = await respuesta.json();
        tokens.guardar(datos.access, datos.refresh);
      })
      .finally(() => {
        renovando = null;
      });
  }
  return renovando;
}

// ---------------------------------------------------------------------------
// pedir(): función que usan todos los servicios
// ---------------------------------------------------------------------------
export async function pedir(ruta, opciones = {}, reintentar = true) {
  const encabezados = { "Content-Type": "application/json" };
  if (tokens.access()) encabezados.Authorization = `Bearer ${tokens.access()}`;

  let respuesta;
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, { ...opciones, headers: encabezados });
  } catch {
    // Django apagado o sin red: no hay código HTTP
    throw errorDeApi(0, null);
  }

  // 401 = token vencido o inválido -> se renueva una vez y se repite la petición
  if (respuesta.status === 401 && reintentar && tokens.refresh()) {
    try {
      await renovarToken();
    } catch (error) {
      tokens.borrar();
      avisarSesionExpirada();
      throw error;
    }
    return pedir(ruta, opciones, false);
  }

  // 204 = se eliminó y no hay contenido que leer
  if (respuesta.status === 204) return null;

  const datos = await respuesta.json().catch(() => null);

  if (!respuesta.ok) {
    if (respuesta.status === 401) {
      tokens.borrar();
      avisarSesionExpirada();
    }
    throw errorDeApi(respuesta.status, datos);
  }

  return datos;
}

// ---------------------------------------------------------------------------
// Texto que se muestra al usuario según el código HTTP
// (nunca se muestran detalles técnicos del servidor)
// ---------------------------------------------------------------------------
export function textoDeError(error, queCosa = "el registro") {
  const detalle = error.datos?.detail;
  switch (error.status) {
    case 0:
      return "No se pudo conectar con la API. ¿Está corriendo Django?";
    case 400:
      return detalle ?? "Revisa los campos marcados.";
    case 401:
      return "Tu sesión expiró. Vuelve a iniciar sesión.";
    case 403:
      return `Acceso denegado. ${detalle ?? "No tienes permisos para esta acción."}`;
    case 404:
      return `No se encontró ${queCosa}. Puede que ya no exista.`;
    case 409:
      return detalle ?? "La operación no se puede realizar en el estado actual.";
    case 429:
      return "Demasiados intentos. Espera un minuto y vuelve a intentarlo.";
    case 502:
    case 503:
    case 504:
      return detalle ?? "El sistema externo no respondió.";
    default:
      return "Ocurrió un error en el servidor. Intenta nuevamente más tarde.";
  }
}

// Formato de pesos chilenos: 150000 -> $150.000
export function pesos(monto) {
  return new Intl.NumberFormat("es-CL", { style: "currency", currency: "CLP" }).format(monto ?? 0);
}
