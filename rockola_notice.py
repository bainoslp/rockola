# SPDX-License-Identifier: GPL-3.0-or-later
"""Barra superior de aviso de nueva versión."""
import webbrowser
import customtkinter as ctk
from rockola_i18n import t


class TopNotice(ctk.CTkFrame):
    """Barra discreta superior: «Nueva versión disponible — Descargar» (con ✕ para ocultarla)."""
    def __init__(self, app, info, on_close):
        s = app.skin
        super().__init__(app, height=30, corner_radius=0, fg_color=s["accent"])
        ctk.CTkLabel(self, text=t("upd.new", version=info['version']), text_color="#ffffff", font=ctk.CTkFont(size=12)).pack(side="left", padx=(14, 6))
        ctk.CTkButton(self, text=t("upd.download"), width=84, height=22, corner_radius=11, fg_color="#ffffff", text_color=s["accent"], hover=False,
                      command=lambda: webbrowser.open(info["url"])).pack(side="left", padx=4, pady=4)
        ctk.CTkButton(self, text="✕", width=26, height=22, fg_color="transparent", text_color="#ffffff", hover=False,
                      command=on_close).pack(side="right", padx=8)
