import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from converter import (
    AUDIO_QUALITY_PRESETS,
    FORMAT_LIMITS,
    SAMPLE_RATES,
    SUPPORTED_FORMATS,
    get_allowed_qualities,
    get_allowed_sample_rates,
    convert_files,
)


class AudioConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Audio Converter")
        self.geometry("860x560")
        self.minsize(720, 480)
        self.configure(padx=18, pady=18)

        self.file_paths = []
        self.output_dir = tk.StringVar(value=os.path.expanduser("~/Desktop"))
        self.status_var = tk.StringVar(value="Ready")

        self._build_ui()
        self._update_format_options()

    def _build_ui(self):
        title_label = ttk.Label(self, text="Convertor audio", font=("Segoe UI", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 12))

        button_row = ttk.Frame(self)
        button_row.pack(fill="x", pady=(0, 10))

        ttk.Button(button_row, text="Select files", command=self.select_files).pack(side="left")
        ttk.Button(button_row, text="Select output folder", command=self.select_output_folder).pack(side="left", padx=(10, 0))
        ttk.Button(button_row, text="Clear list", command=self.clear_files).pack(side="left", padx=(10, 0))

        ttk.Label(self, text="Selected files:").pack(anchor="w")
        self.file_listbox = tk.Listbox(self, height=12, activestyle="none")
        self.file_listbox.pack(fill="both", expand=True, pady=(6, 12))

        settings_frame = ttk.Frame(self)
        settings_frame.pack(fill="x", pady=(0, 12))

        ttk.Label(settings_frame, text="Format output:").pack(side="left")
        self.format_combo = ttk.Combobox(
            settings_frame,
            values=[info["label"] for _, info in sorted(SUPPORTED_FORMATS.items())],
            state="readonly",
            width=16,
        )
        self.format_combo.current(1)
        self.format_combo.bind("<<ComboboxSelected>>", self._update_format_options)
        self.format_combo.pack(side="left", padx=(10, 0))

        ttk.Label(settings_frame, text="Quality:").pack(side="left", padx=(20, 5))
        self.quality_combo = ttk.Combobox(
            settings_frame,
            values=[],
            state="readonly",
            width=18,
        )
        self.quality_combo.pack(side="left")

        ttk.Label(settings_frame, text="Sample rate:").pack(side="left", padx=(20, 5))
        self.sample_rate_combo = ttk.Combobox(
            settings_frame,
            values=[],
            state="readonly",
            width=10,
        )
        self.sample_rate_combo.pack(side="left")

        ttk.Label(settings_frame, text="Output folder:").pack(side="left", padx=(20, 5))
        ttk.Entry(settings_frame, textvariable=self.output_dir, width=34).pack(side="left")

        bottom_bar = ttk.Frame(self)
        bottom_bar.pack(fill="x", pady=(8, 0))
        ttk.Button(bottom_bar, text="Convert", command=self.convert_selected).pack(side="right")

        self.status_bar = ttk.Label(self, textvariable=self.status_var, foreground="#005f73")
        self.status_bar.pack(anchor="w", pady=(8, 0))

    def _update_format_options(self, _event=None):
        format_label = self.format_combo.get().strip().lower()
        format_key = None
        for key, info in SUPPORTED_FORMATS.items():
            if info["label"].lower() == format_label:
                format_key = key
                break

        if format_key is None:
            format_key = "mp3"

        quality_labels = [AUDIO_QUALITY_PRESETS[quality]["label"] for quality in get_allowed_qualities(format_key)]
        self.quality_combo.config(values=quality_labels)
        if quality_labels:
            self.quality_combo.set(quality_labels[0])

        sample_rates = [str(rate) for rate in get_allowed_sample_rates(format_key)]
        self.sample_rate_combo.config(values=sample_rates)
        if sample_rates:
            preferred = "44100" if "44100" in sample_rates else sample_rates[-1]
            self.sample_rate_combo.set(preferred)

    def select_files(self):
        paths = filedialog.askopenfilenames(
            title="Select audio files",
            filetypes=[
                ("Audio files", "*.wav *.mp3 *.flac *.ogg *.aac *.m4a *.aiff *.wma *.opus"),
                ("All files", "*.*"),
            ],
        )
        if not paths:
            return

        for path in paths:
            if path not in self.file_paths:
                self.file_paths.append(path)
                self.file_listbox.insert(tk.END, os.path.basename(path))

        self.status_var.set(f"{len(self.file_paths)} file(s) selected")

    def select_output_folder(self):
        folder = filedialog.askdirectory(title="Select output folder")
        if folder:
            self.output_dir.set(folder)
            self.status_var.set(f"Output folder: {folder}")

    def clear_files(self):
        self.file_paths.clear()
        self.file_listbox.delete(0, tk.END)
        self.status_var.set("List cleared")

    def _resolve_quality_key(self):
        quality_label = self.quality_combo.get().strip().lower()
        for key, info in AUDIO_QUALITY_PRESETS.items():
            if info["label"].lower() == quality_label:
                return key
        return "medium"

    def convert_selected(self):
        if not self.file_paths:
            messagebox.showwarning("No files", "Select at least one audio file before converting.")
            return

        if not self.output_dir.get():
            messagebox.showwarning("Folder missing", "Select an output folder first.")
            return

        selected_format = self.format_combo.get().lower()
        format_key = None
        for key, info in SUPPORTED_FORMATS.items():
            if info["label"].lower() == selected_format:
                format_key = key
                break

        if format_key is None:
            messagebox.showerror("Unsupported format", "The chosen output format is not available.")
            return

        try:
            quality_key = self._resolve_quality_key()
            sample_rate = int(self.sample_rate_combo.get()) if self.sample_rate_combo.get() else None

            self.status_var.set("Conversion in progress...")
            self.update_idletasks()

            converted = convert_files(
                self.file_paths,
                self.output_dir.get(),
                format_key,
                quality=quality_key,
                sample_rate=sample_rate,
            )

            self.status_var.set(f"Done. {len(converted)} file(s) converted.")
            messagebox.showinfo("Success", f"Conversion completed successfully.\n\n{len(converted)} file(s) created.")
        except Exception as exc:  # pragma: no cover - UI feedback path
            self.status_var.set("Conversion failed")
            messagebox.showerror("Error", f"Conversion failed:\n{exc}")


if __name__ == "__main__":
    app = AudioConverterApp()
    app.mainloop()
