"""
Tope de envíos para los formularios que mandan correo y para la búsqueda en PubMed. Se guarda en memoria (un solo proceso):
se reinicia con cada despliegue. El tope diario total cubre a quien falsee su dirección.
"""
import threading
import time
from collections import deque
from urllib.parse import urlsplit

from fastapi import HTTPException, Request

# formulario: (envíos por visitante y por hora, envíos totales por día)
# la encuesta admite más por visitante: puede completarse en tanda desde un mismo lugar
LIMITES = {"contacto": (5, 100), "encuesta": (30, 200), "buscar": (30, 1000)}
AVISO = "Se alcanzó el límite de envíos. Probá de nuevo más tarde."
_HORA, _DIA = 3600, 86400

reloj = time.monotonic
_envios: dict = {}
_candado = threading.Lock()


def reiniciar() -> None:
    _envios.clear()


def _direccion(request: Request) -> str:
    return (request.headers.get("cf-connecting-ip")
            or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
            or (request.client.host if request.client else "?"))


def limitar(request: Request, formulario: str) -> None:
    """Anota un envío o responde 429 si se alcanzó el tope."""
    # los formularios solo se aceptan desde el propio sitio (el navegador informa Origin)
    origen = request.headers.get("origin")
    if request.method == "POST" and origen and urlsplit(origen).netloc != request.headers.get("host"):
        raise HTTPException(403, "Envío no permitido desde otro sitio.")
    por_visitante, por_dia = LIMITES[formulario]
    with _candado:
        ahora = reloj()
        for clave in [c for c, e in _envios.items() if ahora - e[-1] >= _DIA]:
            del _envios[clave]
        cubos = (((formulario, None), por_dia, _DIA),
                 ((formulario, _direccion(request)), por_visitante, _HORA))
        for clave, tope, ventana in cubos:
            envios = _envios.get(clave, deque())
            while envios and ahora - envios[0] >= ventana:
                envios.popleft()
            if len(envios) >= tope:
                espera = int(ventana - (ahora - envios[0])) + 1
                raise HTTPException(429, AVISO, headers={"Retry-After": str(espera)})
        for clave, _, _ in cubos:
            _envios.setdefault(clave, deque()).append(ahora)
