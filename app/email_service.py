import json
import logging
import os
from datetime import datetime
from html import escape
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)

BREVO_EMAIL_URL = "https://api.brevo.com/v3/smtp/email"


def enviar_confirmacion_cita(
    correo_cliente: str,
    nombre_cliente: str,
    cita_id: int,
    fecha_hora_inicio: datetime,
    fecha_hora_fin: datetime,
) -> None:
    _enviar_correo_cita(
        correo_cliente, nombre_cliente, cita_id, fecha_hora_inicio, fecha_hora_fin,
        cancelada=False,
    )


def enviar_cancelacion_cita(
    correo_cliente: str,
    nombre_cliente: str,
    cita_id: int,
    fecha_hora_inicio: datetime,
    fecha_hora_fin: datetime,
) -> None:
    _enviar_correo_cita(
        correo_cliente, nombre_cliente, cita_id, fecha_hora_inicio, fecha_hora_fin,
        cancelada=True,
    )


def _enviar_correo_cita(
    correo_cliente: str,
    nombre_cliente: str,
    cita_id: int,
    fecha_hora_inicio: datetime,
    fecha_hora_fin: datetime,
    *,
    cancelada: bool,
) -> None:
    tipo = "cancelación" if cancelada else "confirmación"
    api_key = os.getenv("BREVO_API_KEY")
    correo_remitente = os.getenv("BREVO_SENDER_EMAIL")
    if not api_key or not correo_remitente:
        logger.warning(
            "No se envió la %s de la cita %s: configura BREVO_API_KEY y "
            "BREVO_SENDER_EMAIL",
            tipo,
            cita_id,
        )
        return

    fecha_inicio = fecha_hora_inicio.strftime("%d/%m/%Y %H:%M")
    fecha_fin = fecha_hora_fin.strftime("%H:%M")
    descripcion = (
        "Tu cita en Belia ha sido cancelada."
        if cancelada else "Tu cita ha sido registrada. Estos son los detalles:"
    )
    despedida = (
        "Esperamos verte pronto."
        if cancelada else "¡Te esperamos!"
    )
    contenido = (
        f"Hola {nombre_cliente},\n\n"
        + (
            f"Tu cita en Belia para el {fecha_inicio} "
            f"y que terminaba a las {fecha_fin} ha sido cancelada.\n"
            if cancelada else
            f"Tu cita en Belia ha sido registrada para el {fecha_inicio} "
            f"y termina a las {fecha_fin}.\n"
        )
        + f"Número de cita: {cita_id}.\n\n{despedida}"
    )
    contenido_html = f"""\
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Tu cita en Belia</title>
</head>
<body style="margin:0; padding:0; background-color:#faf5f6; font-family:Arial, sans-serif; color:#211d1e;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#faf5f6;">
    <tr>
      <td align="center" style="padding:32px 16px;">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px; background-color:#ffffff; border-radius:20px;">
          <tr>
            <td style="background-color:#880d20; padding:24px 28px; border-radius:20px 20px 0 0;">
              <span style="font-size:24px; font-weight:bold; color:#ffffff;">Belia</span><br>
              <span style="font-size:11px; letter-spacing:2px; color:#fbdbe3;">GESTIÓN DE SALÓN</span>
            </td>
          </tr>
          <tr>
            <td style="padding:32px 28px;">
              <p style="margin:0 0 12px; color:#a10924; font-size:12px; font-weight:bold; letter-spacing:1px;">TU CITA EN BELIA</p>
              <h1 style="margin:0 0 16px; font-size:26px; line-height:1.2;">¡Hola, {escape(nombre_cliente)}!</h1>
              <p style="margin:0 0 24px; font-size:15px; line-height:1.6; color:#585153;">{descripcion}</p>
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#fcf1f4; border-radius:14px;">
                <tr>
                  <td style="padding:20px; font-size:15px; line-height:1.8;">
                    <strong style="color:#880d20;">Fecha y hora:</strong> {fecha_inicio}<br>
                    <strong style="color:#880d20;">Hora de fin:</strong> {fecha_fin}<br>
                    <strong style="color:#880d20;">Número de cita:</strong> {cita_id}
                  </td>
                </tr>
              </table>
              <p style="margin:24px 0 0; font-size:16px; font-weight:bold; color:#880d20;">{despedida}</p>
            </td>
          </tr>
          <tr>
            <td style="padding:20px 28px; border-top:1px solid #f4e7eb; color:#8d8184; font-size:12px;">
              Belia · Gestión de salón
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""
    payload = {
        "sender": {
            "name": os.getenv("BREVO_SENDER_NAME", "Belia"),
            "email": correo_remitente,
        },
        "to": [{"email": correo_cliente, "name": nombre_cliente}],
        "subject": (
            "Cancelación de tu cita en Belia" if cancelada
            else "Confirmación de tu cita en Belia"
        ),
        "textContent": contenido,
        "htmlContent": contenido_html,
    }
    request = Request(
        BREVO_EMAIL_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=10):
            logger.info("Correo de %s de la cita %s enviado a Brevo", tipo, cita_id)
    except HTTPError as exc:
        logger.error(
            "Brevo rechazó el correo de %s de la cita %s (HTTP %s)",
            tipo,
            cita_id,
            exc.code,
        )
    except (URLError, TimeoutError) as exc:
        logger.error(
            "No se pudo conectar con Brevo para enviar el correo de %s de la cita %s (%s)",
            tipo,
            cita_id,
            type(exc).__name__,
        )
