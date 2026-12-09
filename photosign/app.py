"""Interfaz de escritorio de PhotoSign 0.1."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
from .metadata import (EDITABLE_TAGS, editable_values, import_descriptive_metadata,
                       read_metadata, save_image, validate_image_path)

FILE_TYPES = [("Imágenes JPEG y WebP", "*.jpg *.jpeg *.webp")]

class PhotoSignApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("PhotoSign 0.1")
        self.root.geometry("1050x720")
        self.root.minsize(850, 580)
        self.current_path: Path | None = None
        self.preview_ref = None
        self.fields = {name: tk.StringVar() for name in EDITABLE_TAGS}
        self._build()

    def _build(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)
        header = ttk.Frame(self.root, padding=12)
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="PhotoSign", font=("Segoe UI", 20, "bold")).pack(side="left")
        ttk.Label(header, text="0.1").pack(side="left", padx=8, pady=(8, 0))
        ttk.Button(header, text="Cargar foto", command=self.load).pack(side="right")

        panes = ttk.Panedwindow(self.root, orient="horizontal")
        panes.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        left, right = ttk.Frame(panes, padding=10), ttk.Frame(panes, padding=10)
        panes.add(left, weight=3); panes.add(right, weight=2)
        ttk.Label(left, text="Fotografía", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.preview = ttk.Label(left, text="Carga una imagen JPEG o WebP", anchor="center")
        self.preview.pack(fill="both", expand=True, pady=10)
        self.path_label = ttk.Label(left, text="Ningún archivo cargado", wraplength=500)
        self.path_label.pack(anchor="w")

        ttk.Label(right, text="Metadatos detectados", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        frame = ttk.Frame(right); frame.pack(fill="both", expand=True, pady=8)
        self.table = ttk.Treeview(frame, columns=("value",), show="tree headings")
        self.table.heading("#0", text="Campo"); self.table.heading("value", text="Valor")
        self.table.column("#0", width=135, stretch=False); self.table.column("value", width=240)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True); scroll.pack(side="right", fill="y")

        ttk.Label(right, text="Editar información descriptiva",
                  font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(8, 4))
        for name, variable in self.fields.items():
            row = ttk.Frame(right); row.pack(fill="x", pady=3)
            ttk.Label(row, text=name, width=13).pack(side="left")
            ttk.Entry(row, textvariable=variable).pack(side="left", fill="x", expand=True)
        ttk.Button(right, text="Importar de…", command=self.import_from).pack(fill="x", pady=(12, 3))
        ttk.Button(right, text="Guardar como…", command=self.save_as).pack(fill="x", pady=3)
        ttk.Label(right, text="Importar de… copia solo descripción, autor y copyright. "
                  "No copia datos de cámara, fecha de captura ni credenciales de autenticidad.",
                  wraplength=380).pack(anchor="w", pady=(8, 0))

    def load(self):
        name = filedialog.askopenfilename(title="Cargar fotografía", filetypes=FILE_TYPES)
        if not name: return
        try:
            path = validate_image_path(name)
            self.current_path = path
            with Image.open(path) as im:
                preview = im.copy()
            preview.thumbnail((700, 520))
            self.preview_ref = ImageTk.PhotoImage(preview)
            self.preview.configure(image=self.preview_ref, text="")
            self.path_label.configure(text=str(path))
            for key, value in read_metadata(path).items():
                pass
            self._refresh()
            for key, variable in self.fields.items():
                variable.set(editable_values(path).get(key, ""))
        except Exception as exc:
            messagebox.showerror("PhotoSign", f"No se pudo cargar la imagen:\\n{exc}")

    def _refresh(self):
        for item in self.table.get_children(): self.table.delete(item)
        if self.current_path:
            for key, value in read_metadata(self.current_path).items():
                self.table.insert("", "end", text=key, values=(value,))

    def import_from(self):
        if not self.current_path:
            messagebox.showinfo("PhotoSign", "Primero carga la fotografía que quieres editar.")
            return
        name = filedialog.askopenfilename(title="Importar información de", filetypes=FILE_TYPES)
        if not name: return
        try:
            reference = validate_image_path(name)
            if reference.resolve() == self.current_path.resolve():
                raise ValueError("Selecciona una fotografía de referencia diferente.")
            values = import_descriptive_metadata(reference)
            for key, variable in self.fields.items():
                variable.set(values.get(key, ""))
            messagebox.showinfo("PhotoSign", "Información descriptiva importada. Revisa los campos y guarda.")
        except Exception as exc:
            messagebox.showerror("PhotoSign", f"No se pudo importar:\\n{exc}")

    def save_as(self):
        if not self.current_path:
            messagebox.showinfo("PhotoSign", "Primero carga una fotografía.")
            return
        suffix = self.current_path.suffix.lower()
        name = filedialog.asksaveasfilename(
            title="Guardar imagen como",
            initialfile=f"{self.current_path.stem}_editada{suffix}",
            defaultextension=suffix, filetypes=FILE_TYPES)
        if not name: return
        try:
            saved = save_image(self.current_path, name,
                               {key: var.get() for key, var in self.fields.items()})
            messagebox.showinfo("PhotoSign", f"Imagen guardada en:\\n{saved}")
        except Exception as exc:
            messagebox.showerror("PhotoSign", f"No se pudo guardar:\\n{exc}")

    def run(self):
        self.root.mainloop()
