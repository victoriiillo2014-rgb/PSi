"""Interfaz PhotoSign 0.2b: explorador, procedencia y edición descriptiva."""
from pathlib import Path
import os
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
from .metadata import (EDITABLE_TAGS, editable_values, read_metadata,
                       save_image, validate_image_path)
from .provenance import inspect_provenance, evaluate_provenance

FILE_TYPES = [("Imágenes admitidas", "*.jpg *.jpeg *.webp *.png *.tif *.tiff"), ("Todos los archivos", "*.*")]
EDIT_TYPES = [("JPEG y WebP", "*.jpg *.jpeg *.webp")]


class PhotoSignApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("PhotoSign 0.2b | VickIA")
        self.root.geometry("1280x820")
        self.root.minsize(1000, 680)
        self.root.configure(bg="#0b1428")
        self._maximize()
        self._set_window_icon()
        self.current_path: Path | None = None
        self.preview_ref = None
        self.fields = {name: tk.StringVar() for name in EDITABLE_TAGS}
        self.metadata = {}
        self._style()
        self._build()

    def _set_window_icon(self):
        if getattr(sys, "frozen", False):
            icon_path = Path(sys.executable).resolve().parent / "Internal" / "assets" / "PhotoSign.ico"
        else:
            icon_path = Path(__file__).resolve().parents[1] / "assets" / "PhotoSign.ico"
        if icon_path.is_file():
            try:
                self.root.iconbitmap(default=str(icon_path))
            except tk.TclError:
                pass

    def _maximize(self):
        try:
            self.root.state("zoomed")
        except tk.TclError:
            try:
                self.root.attributes("-zoomed", True)
            except tk.TclError:
                self.root.geometry(f"{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight()}+0+0")

    def _style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background="#101d35")
        style.configure("Panel.TFrame", background="#142541")
        style.configure("TLabel", background="#101d35", foreground="#e7f2ff", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"), foreground="#f4f9ff")
        style.configure("Sub.TLabel", foreground="#8fc9e8")
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(12, 8), background="#176b91", foreground="white")
        style.map("TButton", background=[("active", "#238db4")])
        style.configure("Selected.TButton", font=("Segoe UI", 10, "bold"), padding=(14, 10), background="#238db4", foreground="white")
        style.configure("Treeview", background="#0d1a2e", foreground="#e7f2ff", fieldbackground="#0d1a2e", rowheight=30, borderwidth=0)
        style.configure("Treeview.Heading", background="#1c3656", foreground="#bdeaff", font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#175b7d")])
        style.configure("TEntry", fieldbackground="#0d1a2e", foreground="#ffffff", insertcolor="white", padding=7)

    def _build(self):
        root = self.root
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        header = ttk.Frame(root, padding=(18, 14))
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="PhotoSign", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="0.2b  ·  EXPLORADOR DE METADATOS", style="Sub.TLabel").pack(side="left", padx=14, pady=(10, 0))
        ttk.Button(header, text="Abrir imagen", command=self.load).pack(side="right")

        body = ttk.Frame(root, padding=(14, 0, 14, 14))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=4)
        body.columnconfigure(1, weight=6)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body, style="Panel.TFrame", padding=12)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)
        ttk.Label(left, text="VISTA PREVIA", style="Sub.TLabel").grid(row=0, column=0, sticky="w")
        self.preview = ttk.Label(left, text="Abre una imagen para comenzar", anchor="center", justify="center")
        self.preview.grid(row=1, column=0, sticky="nsew", pady=12)
        self.path_label = ttk.Label(left, text="Sin imagen cargada", wraplength=430)
        self.path_label.grid(row=2, column=0, sticky="ew")
        ttk.Label(left, text="JPEG · WebP · PNG · TIFF\nLectura técnica y de procedencia", style="Sub.TLabel", justify="left").grid(row=3, column=0, sticky="w", pady=(10, 2))

        right = ttk.Frame(body, style="Panel.TFrame", padding=12)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        nav = ttk.Frame(right)
        nav.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        nav.columnconfigure((0, 1), weight=1)
        self.meta_button = ttk.Button(nav, text="METADATOS", command=lambda: self.show_section("metadata"), style="Selected.TButton")
        self.meta_button.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.prov_button = ttk.Button(nav, text="IA Y PROCEDENCIA", command=lambda: self.show_section("provenance"))
        self.prov_button.grid(row=0, column=1, sticky="ew", padx=(5, 0))

        self.workspace = ttk.Frame(right)
        self.workspace.grid(row=1, column=0, sticky="nsew")
        self.workspace.rowconfigure(0, weight=1)
        self.workspace.columnconfigure(0, weight=1)
        self.meta_tab = ttk.Frame(self.workspace, padding=8)
        self.meta_tab.grid(row=0, column=0, sticky="nsew")
        self.meta_tab.rowconfigure(0, weight=1)
        self.meta_tab.columnconfigure(0, weight=1)
        holder = ttk.Frame(self.meta_tab)
        holder.grid(row=0, column=0, sticky="nsew")
        holder.rowconfigure(0, weight=1)
        holder.columnconfigure(0, weight=1)
        self.table = ttk.Treeview(holder, columns=("value",), show="tree headings")
        self.table.heading("#0", text="Campo")
        self.table.heading("value", text="Valor")
        self.table.column("#0", width=190, stretch=False)
        self.table.column("value", width=560, stretch=True)
        sy = ttk.Scrollbar(holder, orient="vertical", command=self.table.yview)
        sx = ttk.Scrollbar(holder, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")

        self.prov_tab = ttk.Frame(self.workspace, padding=10)
        self.prov_tab.grid(row=0, column=0, sticky="nsew")
        self.prov_tab.rowconfigure(1, weight=1)
        self.prov_tab.columnconfigure(0, weight=1)
        ttk.Label(self.prov_tab, text="INDICADORES DE PROCEDENCIA", style="Sub.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.prov_table = ttk.Treeview(self.prov_tab, columns=("status", "detail"), show="tree headings")
        self.prov_table.heading("#0", text="Indicador")
        self.prov_table.heading("status", text="Estado")
        self.prov_table.heading("detail", text="Dato / interpretación encontrada")
        self.prov_table.column("#0", width=175, stretch=False)
        self.prov_table.column("status", width=175, stretch=False)
        self.prov_table.column("detail", width=520, stretch=True)
        self.prov_table.grid(row=1, column=0, sticky="nsew")
        self.diagnosis = ttk.Label(self.prov_tab, text="Abre una imagen para evaluar sus indicadores.", font=("Segoe UI", 12, "bold"), wraplength=780, justify="left")
        self.diagnosis.grid(row=2, column=0, sticky="ew", pady=(12, 4))
        self.diagnosis_detail = ttk.Label(self.prov_tab, text="Cada indicador muestra el texto o marcador localizado y sus límites.", style="Sub.TLabel", wraplength=780, justify="left")
        self.diagnosis_detail.grid(row=3, column=0, sticky="ew")

        edit = ttk.Frame(right, padding=(4, 12, 4, 0))
        edit.grid(row=2, column=0, sticky="ew")
        edit.columnconfigure(1, weight=1)
        ttk.Label(edit, text="EDICIÓN DESCRIPTIVA", style="Sub.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 7))
        for row, (name, variable) in enumerate(self.fields.items(), start=1):
            ttk.Label(edit, text=name).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=3)
            ttk.Entry(edit, textvariable=variable).grid(row=row, column=1, sticky="ew", pady=3)
        actions = ttk.Frame(edit)
        actions.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(9, 2))
        ttk.Button(actions, text="Guardar", command=self.save_overwrite).pack(side="left", padx=(0, 7))
        ttk.Button(actions, text="Guardar como…", command=self.save_as).pack(side="left")
        ttk.Label(edit, text="Guardar sustituye el archivo cargado. Guardar como crea una copia. Edición disponible para JPEG y WebP; los originales de otros formatos permanecen en modo lectura.", wraplength=700, style="Sub.TLabel").grid(row=5, column=0, columnspan=2, sticky="w", pady=(7, 0))
        self.status = ttk.Label(root, text="Listo · Abre una imagen para comenzar", style="Sub.TLabel", padding=(16, 7))
        self.status.grid(row=2, column=0, sticky="ew")
        self.show_section("metadata")

    def show_section(self, section):
        self.active_section = section
        if section == "metadata":
            self.meta_button.configure(style="Selected.TButton")
            self.prov_button.configure(style="TButton")
            self.meta_tab.tkraise()
        else:
            self.meta_button.configure(style="TButton")
            self.prov_button.configure(style="Selected.TButton")
            self.prov_tab.tkraise()

    def load(self):
        name = filedialog.askopenfilename(title="Abrir imagen", filetypes=FILE_TYPES)
        if not name:
            return
        try:
            path = validate_image_path(name)
            self.current_path = path
            with Image.open(path) as im:
                preview = im.copy()
                preview.thumbnail((900, 900))
            self.preview_ref = ImageTk.PhotoImage(preview)
            self.preview.configure(image=self.preview_ref, text="")
            self.path_label.configure(text=str(path))
            self.metadata = read_metadata(path)
            self._refresh()
            if path.suffix.lower() in {".jpg", ".jpeg", ".webp"}:
                values = editable_values(path)
            else:
                values = {k: "" for k in EDITABLE_TAGS}
            for key, var in self.fields.items():
                var.set(values.get(key, ""))
            editable = path.suffix.lower() in {".jpg", ".jpeg", ".webp"}
            self.status.configure(text=f"Cargada: {path.name} · {'Edición disponible' if editable else 'Modo de lectura: edición no disponible para este formato'}")
        except Exception as exc:
            messagebox.showerror("PhotoSign", f"No se pudo abrir la imagen:\n{exc}")

    def _refresh(self):
        for item in self.table.get_children():
            self.table.delete(item)
        for group, values in self.metadata.items():
            parent = self.table.insert("", "end", text=group, values=(f"{len(values)} campos",), open=group in {"Archivo", "Imagen", "Procedencia"})
            for key, value in values.items():
                self.table.insert(parent, "end", text=key, values=(str(value),))
        for item in self.prov_table.get_children():
            self.prov_table.delete(item)
        if self.current_path:
            findings = inspect_provenance(self.current_path, self.metadata)
            for name, status, detail in findings:
                self.prov_table.insert("", "end", text=name, values=(status, detail))
            result, explanation = evaluate_provenance(findings)
            self.diagnosis.configure(text=result)
            self.diagnosis_detail.configure(text=explanation)

    def _edited_values(self):
        return {key: var.get() for key, var in self.fields.items()}

    def _ensure_editable(self):
        if not self.current_path:
            messagebox.showinfo("PhotoSign", "Primero abre una imagen.")
            return False
        if self.current_path.suffix.lower() not in {".jpg", ".jpeg", ".webp"}:
            messagebox.showinfo("PhotoSign", "En esta versión la edición está disponible para JPEG y WebP.")
            return False
        return True

    def _has_c2pa_marker(self):
        value = self.metadata.get("Procedencia", {}).get("Credenciales C2PA", "")
        return value.startswith("Se han detectado")

    def save_overwrite(self):
        if not self._ensure_editable():
            return
        if self._has_c2pa_marker():
            messagebox.showwarning("PhotoSign", "Se ha localizado una referencia C2PA. El guardado queda bloqueado para no eliminar ni invalidar esos datos de procedencia.")
            return
        if not messagebox.askyesno("Confirmar sustitución", f"Se sobrescribirá la imagen cargada:\n{self.current_path}\n\nSe conservan EXIF e ICC cuando es posible, pero otros bloques (incluidas posibles credenciales C2PA) pueden perderse. ¿Continuar?"):
            return
        temp_path = None
        try:
            fd, temp_name = tempfile.mkstemp(prefix=f".{self.current_path.stem}_photosign_", suffix=self.current_path.suffix, dir=self.current_path.parent)
            os.close(fd)
            temp_path = Path(temp_name)
            save_image(self.current_path, temp_path, self._edited_values())
            os.replace(temp_path, self.current_path)
            self._reload_current()
            self.status.configure(text=f"Guardado: {self.current_path.name} · Archivo actualizado")
            messagebox.showinfo("PhotoSign", "Cambios guardados en la imagen cargada.")
        except Exception as exc:
            if temp_path and temp_path.exists():
                temp_path.unlink(missing_ok=True)
            messagebox.showerror("PhotoSign", f"No se pudo guardar:\n{exc}")

    def save_as(self):
        if not self._ensure_editable():
            return
        if self._has_c2pa_marker():
            messagebox.showwarning("PhotoSign", "Se ha localizado una referencia C2PA. El guardado queda bloqueado para no eliminar ni invalidar esos datos de procedencia.")
            return
        suffix = self.current_path.suffix.lower()
        name = filedialog.asksaveasfilename(title="Guardar imagen como", initialfile=f"{self.current_path.stem}_editada{suffix}", defaultextension=suffix, filetypes=EDIT_TYPES)
        if not name:
            return
        destination = Path(name)
        if destination.resolve() == self.current_path.resolve():
            messagebox.showwarning("PhotoSign", "Para sustituir la imagen cargada utiliza Guardar.")
            return
        if destination.exists() and not messagebox.askyesno("Confirmar reemplazo", "El archivo de destino ya existe. ¿Quieres reemplazarlo?"):
            return
        try:
            saved = save_image(self.current_path, destination, self._edited_values())
            messagebox.showinfo("PhotoSign", f"Copia guardada correctamente:\n{saved}")
            self.status.configure(text=f"Copia guardada: {saved.name} · Original conservado")
        except Exception as exc:
            messagebox.showerror("PhotoSign", f"No se pudo guardar la copia:\n{exc}")

    def _reload_current(self):
        self.metadata = read_metadata(self.current_path)
        self._refresh()
        values = editable_values(self.current_path)
        for key, var in self.fields.items():
            var.set(values.get(key, ""))

    def run(self):
        self.root.mainloop()
