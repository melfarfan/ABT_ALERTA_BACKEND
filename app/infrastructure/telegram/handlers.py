"""Handlers del bot de Telegram (canal de ENTRADA de denuncias).

El bot recibe texto, ubicación y fotos; ejecuta el pipeline multi-agente y
responde al denunciante con su ticket y el resultado de la derivación.
"""
import asyncio
import logging

from telegram import Update
from telegram.ext import ContextTypes

from app.application.factory import crear_pipeline
from app.application.services.denuncia_service import DenunciaService
from app.core.database import SessionLocal
from app.core.exceptions import DenunciaNoEncontradaError
from app.domain.enums import Canal
from app.domain.schemas import DenunciaCrear, ResultadoPipeline

logger = logging.getLogger(__name__)

UBICACION_POR_DEFECTO = (-17.7833, -63.1821)  # Santa Cruz de la Sierra


class TelegramHandlers:
    # ----------------------------------------------------------- comandos
    async def start(self, update: Update, _: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "🌿 Sistema de Denuncias Ambientales ABT\n\n"
            "1. Comparte tu ubicación 📍 (recomendado)\n"
            "2. Envía foto del hecho 📸 (se verifica su autenticidad)\n"
            "3. Describe el problema por texto 📝\n\n"
            "🔍 Consulta tu ticket enviando su código (ABT-XXXXXXXX)"
        )

    async def help_command(self, update: Update, _: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "📖 /start — bienvenida\n/help — esta ayuda\n\n"
            "Envía texto, ubicación o foto para denunciar.\n"
            "Desmonte → se deriva al responsable de desmontes.\n"
            "Incendio → verificación satelital NASA FIRMS + derivación."
        )

    # ------------------------------------------------------------- texto
    async def recibir_texto(self, update: Update,
                            context: ContextTypes.DEFAULT_TYPE):
        mensaje = update.message.text.strip()
        if mensaje.upper().startswith("ABT-"):
            await self._consultar_ticket(update, mensaje.upper())
            return

        lat, lon = self._ubicacion(context)
        denuncia = DenunciaCrear(
            canal=Canal.TELEGRAM,
            descripcion=self._con_contexto_imagen(context, mensaje),
            latitud=lat,
            longitud=lon,
            nombre_denunciante="Anónimo",  # privacidad del denunciante
        )
        imagen = context.user_data.pop("imagen_pendiente", None)
        metadata = context.user_data.pop("imagen_metadata", {})

        await update.message.reply_text("⏳ Procesando tu denuncia...")
        try:
            resultado = await asyncio.to_thread(
                self._procesar, denuncia, imagen, metadata
            )
        except Exception as exc:
            logger.exception("Error procesando denuncia")
            await update.message.reply_text(f"❌ Error: {str(exc)[:150]}")
            return

        await update.message.reply_text(self._formatear_resultado(resultado))
        context.user_data.clear()

    # --------------------------------------------------------- ubicación
    async def recibir_ubicacion(self, update: Update,
                                context: ContextTypes.DEFAULT_TYPE):
        loc = update.message.location
        context.user_data["latitud"] = loc.latitude
        context.user_data["longitud"] = loc.longitude
        await update.message.reply_text(
            f"📍 Ubicación registrada ({loc.latitude:.4f}, {loc.longitude:.4f}).\n"
            "Ahora envía la foto o la descripción del problema."
        )

    # -------------------------------------------------------------- foto
    async def recibir_foto(self, update: Update,
                           context: ContextTypes.DEFAULT_TYPE):
        photo = update.message.photo[-1]
        file = await photo.get_file()
        datos = bytes(await file.download_as_bytearray())

        caption = (update.message.caption or "").strip()
        context.user_data["imagen_pendiente"] = datos
        context.user_data["imagen_metadata"] = {
            "filename": f"telegram_{file.file_unique_id}.jpg",
            "file_size": len(datos),
            "mime_type": "image/jpeg",
        }

        if caption:
            # Foto + descripción en un solo mensaje: procesar de inmediato
            update.message.text = caption
            await self.recibir_texto(update, context)
            return

        await update.message.reply_text(
            "📸 Foto recibida. Ahora envía una breve descripción del problema "
            "(la foto será verificada por IA antes de guardarse)."
        )

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _procesar(denuncia: DenunciaCrear, imagen, metadata) -> ResultadoPipeline:
        db = SessionLocal()
        try:
            return crear_pipeline(db).procesar(denuncia, imagen, metadata)
        finally:
            db.close()

    async def _consultar_ticket(self, update: Update, ticket_id: str):
        db = SessionLocal()
        try:
            denuncia = DenunciaService(db).obtener(ticket_id)
            await update.message.reply_text(
                f"📋 Ticket {ticket_id}\n"
                f"Estado: {denuncia.estado.value.upper()}\n"
                f"Categoría: {denuncia.categoria.value}\n"
                f"Prioridad: {denuncia.prioridad.value.upper()}"
            )
        except DenunciaNoEncontradaError:
            await update.message.reply_text(f"❌ No existe el ticket {ticket_id}")
        finally:
            db.close()

    @staticmethod
    def _ubicacion(context: ContextTypes.DEFAULT_TYPE) -> tuple[float, float]:
        return (
            context.user_data.get("latitud", UBICACION_POR_DEFECTO[0]),
            context.user_data.get("longitud", UBICACION_POR_DEFECTO[1]),
        )

    @staticmethod
    def _con_contexto_imagen(context: ContextTypes.DEFAULT_TYPE,
                             mensaje: str) -> str:
        return mensaje

    @staticmethod
    def _formatear_resultado(r: ResultadoPipeline) -> str:
        lineas = [
            "✅ ¡Denuncia registrada!",
            f"📌 Ticket: {r.ticket_id}",
            f"🏷️ Categoría: {r.categoria.value.upper()}",
            f"⚠️ Prioridad: {r.prioridad.value.upper()}",
        ]
        if r.evidencia_rechazada:
            lineas.append(
                f"🚫 Foto RECHAZADA (no se guardó): {r.evidencia_rechazada}"
            )
        elif r.evidencia_guardada:
            lineas.append("📸 Evidencia verificada y guardada (MinIO)")
        if r.area_protegida and r.area_protegida.en_area_protegida:
            lineas.append(f"🌳 Área protegida: {r.area_protegida.nombre_area}")
        if r.firms and r.firms.verificado:
            estado = "✅ Confirmado" if r.firms.confirmado else "⚠️ No confirmado"
            lineas.append(f"🛰️ NASA FIRMS: {estado} — {r.firms.detalle}")
        if r.derivado_a:
            lineas.append(f"📤 Derivado a: {r.derivado_a} ({r.modo_envio})")
        lineas.append("🔹 Guarda tu ticket para seguimiento.")
        return "\n".join(lineas)
