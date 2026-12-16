
import customtkinter as ctk
from tkinter import filedialog, messagebox
from threading import Thread

from core.adb import get_devices as get_adb_devices
from core.adb import sideload
from core.adb import run_adb
import shlex

from core.fastboot import get_devices as get_fastboot_devices
from core.flash_engine import flash_image, PARTITIONS
from core.heimdall import get_version, detect_device
from xml_engine.executor import MotorolaXMLPreview


class MainWindow(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("Custom Flasher 2.0.1")
        self.geometry("1100x700")
        self.minsize(900, 600)

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(
            self,
            width=220,
            corner_radius=0,
            fg_color="#F1F3F8"
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="CUSTOM\nFLASHER",
            font=("Segoe UI", 25, "bold"),
            text_color="#2563EB"
        ).pack(pady=(35, 5))

        ctk.CTkLabel(
            self.sidebar,
            text="Version 2.0.1",
            text_color="#64748B"
        ).pack(pady=(0, 35))

        # Navigation
        ctk.CTkButton(
            self.sidebar,
            text="Fastboot",
            command=self.show_flashing
        ).pack(fill="x", padx=15, pady=8)

        ctk.CTkButton(
            self.sidebar,
            text="ADB Sideload",
            command=self.show_adb_sideload
        ).pack(fill="x", padx=15, pady=8)

        ctk.CTkButton(
            self.sidebar,
            text="ADB Terminal",
            command=self.show_adb_terminal
        ).pack(fill="x", padx=15, pady=8)

        ctk.CTkButton(
            self.sidebar,
            text="Samsung",
            command=self.show_samsung
        ).pack(fill="x", padx=15, pady=8)

        ctk.CTkButton(
            self.sidebar,
            text="Motorola XML",
            command=self.show_motorola_xml
        ).pack(fill="x", padx=15, pady=8)

        # Main content
        self.content_host = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color="#FFFFFF"
        )
        self.content_host.grid(row=0, column=1, sticky="nsew")
        self.content_host.grid_columnconfigure(0, weight=1)
        self.content_host.grid_rowconfigure(0, weight=1)

        self.pages = {}
        self.page_snapshots = {}
        self.current_page = None
        self.console = None
        self.adb_terminal_output = None
        self.adb_command_entry = None
        self.adb_run_button = None
        self.show_flashing()

    # -----------------------------------------
    # GENERAL UI FUNCTIONS
    # -----------------------------------------

    PAGE_ATTRIBUTES = (
        "console",
        "device_var", "device_menu", "image_var", "partition_var", "flash_button",
        "adb_device_var", "adb_device_menu", "zip_var", "sideload_button",
        "motorola_xml_path", "motorola_firmware_dir", "motorola_parse_button",
        "motorola_execution_status", "motorola_preview",
        "adb_terminal_output", "adb_command_entry", "adb_run_button",
        "samsung_status", "heimdall_version_button", "samsung_detect_button",
    )

    @property
    def content(self):
        return self._active_page

    def activate_page(self, page_name):
        """Show a cached page, or create its frame the first time."""
        if self.current_page is not None:
            self.page_snapshots[self.current_page] = {
                name: getattr(self, name, None)
                for name in self.PAGE_ATTRIBUTES
            }

        for frame in self.pages.values():
            frame.grid_remove()

        if page_name in self.pages:
            self._active_page = self.pages[page_name]
            self.current_page = page_name
            for name, value in self.page_snapshots.get(page_name, {}).items():
                setattr(self, name, value)
            self._active_page.grid()
            return False

        frame = ctk.CTkFrame(self.content_host, corner_radius=0, fg_color="#FFFFFF")
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)
        self.pages[page_name] = frame
        self._active_page = frame
        self.current_page = page_name
        return True

    def create_console(self, row):
        ctk.CTkLabel(
            self.content,
            text="Operation Console",
            font=("Segoe UI", 14, "bold")
        ).grid(
            row=row,
            column=0,
            padx=35,
            sticky="w"
        )

        self.console = ctk.CTkTextbox(
            self.content,
            height=160,
            font=("Consolas", 12)
        )
        self.console.grid(
            row=row + 1,
            column=0,
            padx=35,
            pady=10,
            sticky="nsew"
        )

        self.content.grid_rowconfigure(row + 1, weight=1)

    def log(self, message):
        if self.console is not None:
            try:
                self.console.insert("end", str(message) + "\n")
                self.console.see("end")
            except Exception:
                pass

    # -----------------------------------------
    # FASTBOOT PAGE
    # -----------------------------------------

    def show_flashing(self):
        if not self.activate_page("fastboot"):
            return

        ctk.CTkLabel(
            self.content,
            text="Fastboot Flash",
            font=("Segoe UI", 30, "bold"),
            text_color="#172554"
        ).grid(
            row=0,
            column=0,
            padx=35,
            pady=(30, 5),
            sticky="w"
        )

        ctk.CTkLabel(
            self.content,
            text="Flash Android IMG files to manually selected partitions.",
            text_color="#64748B"
        ).grid(
            row=1,
            column=0,
            padx=35,
            pady=(0, 25),
            sticky="w"
        )

        ctk.CTkLabel(
            self.content,
            text="Connected Fastboot device",
            font=("Segoe UI", 14, "bold")
        ).grid(
            row=2,
            column=0,
            padx=35,
            pady=(5, 8),
            sticky="w"
        )

        device_frame = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )
        device_frame.grid(
            row=3,
            column=0,
            padx=35,
            sticky="ew"
        )
        device_frame.grid_columnconfigure(0, weight=1)

        self.device_var = ctk.StringVar(
            value="No devices found"
        )

        self.device_menu = ctk.CTkOptionMenu(
            device_frame,
            variable=self.device_var,
            values=["No devices found"],
            width=400
        )
        self.device_menu.grid(
            row=0,
            column=0,
            sticky="w"
        )

        ctk.CTkButton(
            device_frame,
            text="Refresh",
            width=100,
            command=self.refresh_devices
        ).grid(
            row=0,
            column=1,
            padx=10
        )

        # Image selection
        ctk.CTkLabel(
            self.content,
            text="Select IMG file",
            font=("Segoe UI", 14, "bold")
        ).grid(
            row=4,
            column=0,
            padx=35,
            pady=(25, 8),
            sticky="w"
        )

        image_frame = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )
        image_frame.grid(
            row=5,
            column=0,
            padx=35,
            sticky="ew"
        )
        image_frame.grid_columnconfigure(0, weight=1)

        self.image_var = ctk.StringVar()

        ctk.CTkEntry(
            image_frame,
            textvariable=self.image_var,
            placeholder_text="Choose an IMG file..."
        ).grid(
            row=0,
            column=0,
            sticky="ew"
        )

        ctk.CTkButton(
            image_frame,
            text="Browse",
            width=100,
            command=self.browse_image
        ).grid(
            row=0,
            column=1,
            padx=10
        )

        # Partition selection
        ctk.CTkLabel(
            self.content,
            text="Select partition manually",
            font=("Segoe UI", 14, "bold")
        ).grid(
            row=6,
            column=0,
            padx=35,
            pady=(25, 8),
            sticky="w"
        )

        self.partition_var = ctk.StringVar(
            value="Select partition"
        )

        ctk.CTkOptionMenu(
            self.content,
            variable=self.partition_var,
            values=["Select partition"] + PARTITIONS,
            width=250
        ).grid(
            row=7,
            column=0,
            padx=35,
            sticky="w"
        )

        # Flash button
        self.flash_button = ctk.CTkButton(
            self.content,
            text="Flash Image",
            height=45,
            width=200,
            font=("Segoe UI", 15, "bold"),
            command=self.start_flash
        )
        self.flash_button.grid(
            row=8,
            column=0,
            padx=35,
            pady=25,
            sticky="w"
        )

        self.create_console(9)

        self.log("Custom Flasher 2.0.1 initialized.")
        self.log("Ready for Fastboot operations.")

        self.refresh_devices()

    def refresh_devices(self):
        if getattr(self, "_fastboot_refreshing", False):
            return
        self._fastboot_refreshing = True
        try:
            self.device_menu.configure(state="disabled")
        except Exception:
            pass
        Thread(target=self.fastboot_detection_worker, daemon=True).start()

    def fastboot_detection_worker(self):
        try:
            devices = get_fastboot_devices()
            error = None
        except Exception as exc:
            devices, error = [], str(exc)
        self.after(0, lambda: self.finish_fastboot_detection(devices, error))

    def finish_fastboot_detection(self, devices, error):
        self._fastboot_refreshing = False
        try:
            self.device_menu.configure(state="normal")
            if error:
                self.log(f"Fastboot detection error: {error}")
            elif devices:
                self.device_menu.configure(values=devices)
                if self.device_var.get() not in devices:
                    self.device_var.set(devices[0])
                self.log(f"Found {len(devices)} Fastboot device(s).")
            else:
                self.device_menu.configure(values=["No devices found"])
                self.device_var.set("No devices found")
                self.log("No Fastboot devices detected.")
        except Exception:
            pass

    def browse_image(self):
        path = filedialog.askopenfilename(
            title="Select Android IMG",
            filetypes=[("Android Image", "*.img")]
        )

        if path:
            self.image_var.set(path)
            self.log(f"Selected image: {path}")

    def start_flash(self):
        serial = self.device_var.get()
        image = self.image_var.get()
        partition = self.partition_var.get()

        if serial == "No devices found":
            messagebox.showerror(
                "Device Error",
                "Connect a Fastboot device first."
            )
            return

        if not image:
            messagebox.showerror(
                "Image Error",
                "Select an IMG file first."
            )
            return

        if partition not in PARTITIONS:
            messagebox.showerror(
                "Partition Error",
                "Select a partition first."
            )
            return

        confirmed = messagebox.askyesno(
            "Confirm Flash",
            f"Device: {serial}\n"
            f"Partition: {partition}\n"
            f"Image: {image}\n\n"
            "Flashing an incompatible image can make a device unusable.\n"
            "Have you verified device and partition compatibility?"
        )

        if not confirmed:
            return

        self.flash_button.configure(state="disabled")
        self.log(f"Starting Fastboot operation: {partition}")

        Thread(
            target=self.flash_worker,
            args=(serial, image, partition),
            daemon=True
        ).start()

    def flash_worker(self, serial, image, partition):
        try:
            success, output = flash_image(
                serial,
                image,
                partition
            )
        except Exception as error:
            success, output = False, str(error)

        self.after(
            0,
            lambda: self.finish_flash(success, output)
        )

    def finish_flash(self, success, output):
        self.log(output or "No command output.")

        if success:
            self.log("FASTBOOT OPERATION COMPLETED.")
            messagebox.showinfo(
                "Operation Complete",
                "Fastboot command completed successfully."
            )
        else:
            self.log("FASTBOOT OPERATION FAILED.")
            messagebox.showerror(
                "Operation Failed",
                str(output) or "Unknown error."
            )

        try:
            if self.flash_button.winfo_exists():
                self.flash_button.configure(state="normal")
        except Exception:
            pass

    # -----------------------------------------
    # ADB SIDELOAD PAGE
    # -----------------------------------------

    def show_adb_sideload(self):
        if not self.activate_page("adb_sideload"):
            return

        ctk.CTkLabel(
            self.content,
            text="ADB Sideload",
            font=("Segoe UI", 30, "bold"),
            text_color="#172554"
        ).grid(
            row=0,
            column=0,
            padx=35,
            pady=(30, 5),
            sticky="w"
        )

        ctk.CTkLabel(
            self.content,
            text="Send a compatible update ZIP to a device in recovery sideload mode.",
            text_color="#64748B"
        ).grid(
            row=1,
            column=0,
            padx=35,
            pady=(0, 25),
            sticky="w"
        )

        ctk.CTkLabel(
            self.content,
            text="Connected ADB device",
            font=("Segoe UI", 14, "bold")
        ).grid(
            row=2,
            column=0,
            padx=35,
            pady=8,
            sticky="w"
        )

        device_frame = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )
        device_frame.grid(
            row=3,
            column=0,
            padx=35,
            sticky="ew"
        )
        device_frame.grid_columnconfigure(0, weight=1)

        self.adb_device_var = ctk.StringVar(
            value="No devices found"
        )

        self.adb_device_menu = ctk.CTkOptionMenu(
            device_frame,
            variable=self.adb_device_var,
            values=["No devices found"],
            width=400
        )
        self.adb_device_menu.grid(
            row=0,
            column=0,
            sticky="w"
        )

        ctk.CTkButton(
            device_frame,
            text="Refresh",
            width=100,
            command=self.refresh_adb_devices
        ).grid(
            row=0,
            column=1,
            padx=10
        )

        # ZIP selection
        ctk.CTkLabel(
            self.content,
            text="Select update ZIP",
            font=("Segoe UI", 14, "bold")
        ).grid(
            row=4,
            column=0,
            padx=35,
            pady=(25, 8),
            sticky="w"
        )

        zip_frame = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )
        zip_frame.grid(
            row=5,
            column=0,
            padx=35,
            sticky="ew"
        )
        zip_frame.grid_columnconfigure(0, weight=1)

        self.zip_var = ctk.StringVar()

        ctk.CTkEntry(
            zip_frame,
            textvariable=self.zip_var,
            placeholder_text="Choose an update ZIP..."
        ).grid(
            row=0,
            column=0,
            sticky="ew"
        )

        ctk.CTkButton(
            zip_frame,
            text="Browse",
            width=100,
            command=self.browse_zip
        ).grid(
            row=0,
            column=1,
            padx=10
        )

        self.sideload_button = ctk.CTkButton(
            self.content,
            text="Start ADB Sideload",
            height=45,
            width=200,
            command=self.start_sideload
        )
        self.sideload_button.grid(
            row=6,
            column=0,
            padx=35,
            pady=25,
            sticky="w"
        )

        self.create_console(7)

        self.log("ADB Sideload mode initialized.")
        self.refresh_adb_devices()

    def refresh_adb_devices(self):
        if getattr(self, "_adb_refreshing", False):
            return
        self._adb_refreshing = True
        try:
            self.adb_device_menu.configure(state="disabled")
        except Exception:
            pass
        Thread(target=self.adb_detection_worker, daemon=True).start()

    def adb_detection_worker(self):
        try:
            devices = get_adb_devices()
            error = None
        except Exception as exc:
            devices, error = [], str(exc)
        self.after(0, lambda: self.finish_adb_detection(devices, error))

    def finish_adb_detection(self, devices, error):
        self._adb_refreshing = False
        try:
            self.adb_device_menu.configure(state="normal")
            if error:
                self.log(f"ADB detection error: {error}")
                return
            serials = [d["serial"] for d in devices if d.get("serial")]
            if serials:
                self.adb_device_menu.configure(values=serials)
                if self.adb_device_var.get() not in serials:
                    self.adb_device_var.set(serials[0])
                self.log(f"Found {len(serials)} ADB device(s).")
                for device in devices:
                    if device.get("serial"):
                        self.log(f"{device['serial']}: {device.get('status', 'unknown')}")
            else:
                self.adb_device_menu.configure(values=["No devices found"])
                self.adb_device_var.set("No devices found")
                self.log("No ADB devices detected.")
        except Exception:
            pass

    def browse_zip(self):
        path = filedialog.askopenfilename(
            title="Select Update ZIP",
            filetypes=[("ZIP files", "*.zip")]
        )

        if path:
            self.zip_var.set(path)
            self.log(f"Selected ZIP: {path}")

    def start_sideload(self):
        serial = self.adb_device_var.get()
        zip_path = self.zip_var.get()

        if serial == "No devices found":
            messagebox.showerror(
                "Device Error",
                "Connect a device in recovery ADB sideload mode."
            )
            return

        if not zip_path:
            messagebox.showerror(
                "File Error",
                "Select an update ZIP first."
            )
            return

        confirmed = messagebox.askyesno(
            "Confirm ADB Sideload",
            f"Device: {serial}\n"
            f"Update: {zip_path}\n\n"
            "Only continue if this update package is intended "
            "for this exact device and recovery environment."
        )

        if not confirmed:
            return

        self.sideload_button.configure(state="disabled")
        self.log("Starting ADB Sideload...")

        Thread(
            target=self.sideload_worker,
            args=(serial, zip_path),
            daemon=True
        ).start()

    def sideload_worker(self, serial, zip_path):
        try:
            success, output = sideload(
                serial,
                zip_path
            )
        except Exception as error:
            success, output = False, str(error)

        self.after(
            0,
            lambda: self.finish_sideload(success, output)
        )

    def finish_sideload(self, success, output):
        self.log(output or "No command output.")

        if success:
            self.log("ADB SIDELOAD COMMAND COMPLETED.")
            messagebox.showinfo(
                "Sideload Complete",
                "ADB sideload command completed."
            )
        else:
            self.log("ADB SIDELOAD FAILED.")
            messagebox.showerror(
                "Sideload Failed",
                str(output) or "Unknown error."
            )

        try:
            if self.sideload_button.winfo_exists():
                self.sideload_button.configure(state="normal")
        except Exception:
            pass


    # -----------------------------------------
    # MOTOROLA XML PAGE (READ-ONLY PREVIEW)
    # -----------------------------------------

    def show_motorola_xml(self):
        if not self.activate_page("motorola_xml"):
            return
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(6, weight=1)

        ctk.CTkLabel(
            self.content,
            text="Motorola XML Firmware",
            font=("Segoe UI", 30, "bold"),
            text_color="#172554"
        ).grid(
            row=0, column=0, padx=35, pady=(25, 5), sticky="w"
        )

        ctk.CTkLabel(
            self.content,
            text="Load and inspect a Motorola flashfile.xml. Preview only; no commands are executed.",
            text_color="#64748B",
            wraplength=850
        ).grid(
            row=1, column=0, padx=35, pady=(0, 18), sticky="w"
        )

        ctk.CTkLabel(
            self.content,
            text="Motorola firmware XML",
            font=("Segoe UI", 14, "bold")
        ).grid(
            row=2, column=0, padx=35, pady=(5, 7), sticky="w"
        )

        xml_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        xml_frame.grid(row=3, column=0, padx=35, sticky="ew")
        xml_frame.grid_columnconfigure(0, weight=1)

        self.motorola_xml_path = ctk.StringVar()

        ctk.CTkEntry(
            xml_frame,
            textvariable=self.motorola_xml_path,
            placeholder_text="Select flashfile.xml..."
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkButton(
            xml_frame,
            text="Browse XML",
            width=110,
            command=self.browse_motorola_xml
        ).grid(row=0, column=1, padx=(10, 0))

        ctk.CTkLabel(
            self.content,
            text="Firmware folder (optional, for checking image filenames)",
            font=("Segoe UI", 14, "bold")
        ).grid(
            row=4, column=0, padx=35, pady=(16, 7), sticky="w"
        )

        folder_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        folder_frame.grid(row=5, column=0, padx=35, sticky="ew")
        folder_frame.grid_columnconfigure(0, weight=1)

        self.motorola_firmware_dir = ctk.StringVar()

        ctk.CTkEntry(
            folder_frame,
            textvariable=self.motorola_firmware_dir,
            placeholder_text="Optional: select the extracted firmware folder..."
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkButton(
            folder_frame,
            text="Browse Folder",
            width=110,
            command=self.browse_motorola_firmware_folder
        ).grid(row=0, column=1, padx=(10, 0))

        action_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        action_frame.grid(
            row=6, column=0, padx=35, pady=(15, 8), sticky="ew"
        )
        action_frame.grid_columnconfigure(0, weight=1)

        self.motorola_parse_button = ctk.CTkButton(
            action_frame,
            text="Parse and Validate XML",
            height=40,
            command=self.load_motorola_xml
        )
        self.motorola_parse_button.grid(row=0, column=0, sticky="w")

        self.motorola_execution_status = ctk.CTkLabel(
            action_frame,
            text="XML execution: DISABLED",
            text_color="#B45309",
            font=("Segoe UI", 12, "bold")
        )
        self.motorola_execution_status.grid(
            row=0, column=1, padx=(15, 0), sticky="e"
        )

        self.motorola_preview = ctk.CTkTextbox(
            self.content,
            font=("Consolas", 12),
            wrap="word"
        )
        self.motorola_preview.grid(
            row=7, column=0, padx=35, pady=(5, 25), sticky="nsew"
        )
        self.content.grid_rowconfigure(7, weight=1)

        self.motorola_preview.insert(
            "end",
            "Motorola XML preview is ready.\\n\\n"
            "1. Select a Motorola flashfile.xml.\\n"
            "2. Optionally select the extracted firmware folder.\\n"
            "3. Click 'Parse and Validate XML'.\\n\\n"
            "This page only reads and validates XML. It does not flash, "
            "erase, reboot, or execute commands.\\n"
        )
        self.motorola_preview.configure(state="disabled")

    def browse_motorola_xml(self):
        path = filedialog.askopenfilename(
            title="Select Motorola flashfile.xml",
            filetypes=[("XML files", "*.xml"), ("All files", "*.*")]
        )
        if path:
            self.motorola_xml_path.set(path)
            self.log(f"Selected Motorola XML: {path}")

    def browse_motorola_firmware_folder(self):
        path = filedialog.askdirectory(
            title="Select extracted Motorola firmware folder"
        )
        if path:
            self.motorola_firmware_dir.set(path)
            self.log(f"Selected Motorola firmware folder: {path}")

    def load_motorola_xml(self):
        xml_path = self.motorola_xml_path.get().strip()
        firmware_dir = self.motorola_firmware_dir.get().strip() or None
        if not xml_path:
            messagebox.showerror("XML File Required", "Select a Motorola flashfile.xml first.")
            return
        self.motorola_parse_button.configure(state="disabled")
        self.log("Parsing Motorola XML in read-only mode...")
        Thread(
            target=self.motorola_xml_worker,
            args=(xml_path, firmware_dir),
            daemon=True
        ).start()

    def motorola_xml_worker(self, xml_path, firmware_dir):
        try:
            result = MotorolaXMLPreview().load(xml_path, firmware_dir)
            error = None
        except Exception as exc:
            result, error = None, str(exc)
        self.after(0, lambda: self.finish_motorola_xml(result, error))

    def finish_motorola_xml(self, result, error):
        try:
            if error:
                messagebox.showerror("XML Preview Error", f"Could not preview XML:\n{error}")
                self.log(f"Motorola XML preview error: {error}")
            else:
                self.display_motorola_xml_result(result)
                self.log(result.get("message", "XML preview finished."))
        finally:
            try:
                self.motorola_parse_button.configure(state="normal")
            except Exception:
                pass

    def display_motorola_xml_result(self, result):
        lines = [
            "MOTOROLA XML FIRMWARE PREVIEW",
            "=" * 60,
            "Execution: DISABLED",
            "This is a read-only preview. No firmware commands were run.",
            ""
        ]

        if not result.get("success"):
            lines.extend([
                "XML LOAD FAILED",
                result.get("message", "Unknown XML error.")
            ])
        else:
            metadata = result.get("metadata", {})
            lines.extend([
                f"File: {metadata.get('filename', 'Unknown')}",
                f"Root element: {metadata.get('root_tag', 'Unknown')}",
                "",
                "FIRMWARE STEPS",
                "-" * 60
            ])

            for step in result.get("steps", []):
                lines.extend([
                    f"Step {step.get('number', '?')}",
                    f"  Operation: {step.get('operation', 'unknown')}",
                    f"  Partition: {step.get('partition') or '(not specified)'}",
                    f"  File: {step.get('filename') or '(not specified)'}",
                    ""
                ])

            validation = result.get("validation") or {}
            lines.extend([
                "VALIDATION",
                "-" * 60,
                validation.get("message", "No validation result."),
                f"Steps checked: {validation.get('steps_checked', 0)}",
                ""
            ])

            errors = validation.get("errors", [])
            warnings = validation.get("warnings", [])

            lines.append("Errors:")
            lines.extend([f"  - {item}" for item in errors] or ["  None"])

            lines.append("")
            lines.append("Warnings:")
            lines.extend([f"  - {item}" for item in warnings] or ["  None"])

        self.motorola_preview.configure(state="normal")
        self.motorola_preview.delete("1.0", "end")
        self.motorola_preview.insert("end", "\n".join(lines))
        self.motorola_preview.configure(state="disabled")


    # -----------------------------------------
    # ADB TERMINAL PAGE
    # -----------------------------------------

    def show_adb_terminal(self):
        if not self.activate_page("adb_terminal"):
            return
        self.content.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            self.content,
            text="ADB Terminal",
            font=("Segoe UI", 30, "bold"),
            text_color="#172554"
        ).grid(row=0, column=0, padx=35, pady=(30, 5), sticky="w")

        ctk.CTkLabel(
            self.content,
            text="Run supported Android Debug Bridge commands for a connected device.",
            text_color="#64748B"
        ).grid(row=1, column=0, padx=35, pady=(0, 12), sticky="w")

        self.adb_terminal_output = ctk.CTkTextbox(
            self.content, font=("Consolas", 12), wrap="word"
        )
        self.adb_terminal_output.grid(
            row=2, column=0, padx=35, pady=10, sticky="nsew"
        )
        self.adb_terminal_output.configure(state="disabled")

        command_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        command_frame.grid(row=3, column=0, padx=35, pady=(5, 8), sticky="ew")
        command_frame.grid_columnconfigure(0, weight=1)

        self.adb_command_entry = ctk.CTkEntry(
            command_frame,
            placeholder_text="adb devices  |  adb reboot bootloader",
            font=("Consolas", 13),
            height=40
        )
        self.adb_command_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")
        self.adb_command_entry.bind("<Return>", self.run_adb_terminal_command)

        self.adb_run_button = ctk.CTkButton(
            command_frame, text="Run", width=100,
            command=self.run_adb_terminal_command
        )
        self.adb_run_button.grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            command_frame, text="Clear", width=80,
            fg_color="#64748B", hover_color="#475569",
            command=self.clear_adb_terminal
        ).grid(row=0, column=2)

        ctk.CTkLabel(
            self.content,
            text=(
                "Supported: adb devices, adb version, adb get-state, "
                "adb get-serialno, adb reboot [system|bootloader|recovery]. "
                "After adb devices, unlock your phone and accept its USB debugging prompt."
            ),
            text_color="#64748B", justify="left", wraplength=850
        ).grid(row=4, column=0, padx=35, pady=(0, 15), sticky="w")

        self.write_adb_terminal("Custom Flasher ADB Terminal ready.")
        self.write_adb_terminal("Connect your phone with USB debugging enabled, then run: adb devices")
        self.write_adb_terminal("Commands are limited to safe device checks and reboot targets.\n")

    def write_adb_terminal(self, message):
        if self.adb_terminal_output is None:
            return
        try:
            self.adb_terminal_output.configure(state="normal")
            self.adb_terminal_output.insert("end", str(message) + "\n")
            self.adb_terminal_output.see("end")
            self.adb_terminal_output.configure(state="disabled")
        except Exception:
            pass

    def clear_adb_terminal(self):
        if self.adb_terminal_output is None:
            return
        self.adb_terminal_output.configure(state="normal")
        self.adb_terminal_output.delete("1.0", "end")
        self.adb_terminal_output.configure(state="disabled")

    def run_adb_terminal_command(self, event=None):
        if self.adb_command_entry is None or self.adb_run_button is None:
            return

        command_text = self.adb_command_entry.get().strip()
        if not command_text:
            return

        self.adb_command_entry.delete(0, "end")
        self.write_adb_terminal(f"> {command_text}")

        try:
            parts = shlex.split(command_text, posix=False)
            parts = [part.strip('"') for part in parts]
        except ValueError as error:
            self.write_adb_terminal(f"Command parsing error: {error}")
            return

        if parts and parts[0] == "$":
            parts = parts[1:]
        elif parts and parts[0].lower() == "$adb":
            parts = parts[1:]
        elif parts and parts[0].lower() == "adb":
            parts = parts[1:]

        device_args = []
        if parts and parts[0] == "-s":
            if len(parts) < 3:
                self.write_adb_terminal("Usage: adb -s SERIAL COMMAND")
                return
            device_args = ["-s", parts[1]]
            parts = parts[2:]

        if not parts:
            self.write_adb_terminal("Enter an ADB command, for example: adb devices")
            return

        allowed = {"devices", "version", "get-state", "get-serialno", "reboot"}
        command = parts[0].lower()
        if command not in allowed:
            self.write_adb_terminal(
                "Blocked: this terminal currently supports devices, version, "
                "get-state, get-serialno and reboot only."
            )
            return

        args = device_args + parts
        if command == "devices":
            if device_args:
                self.write_adb_terminal("The -s option is not used with adb devices.")
                return
            if len(parts) > 2 or (len(parts) == 2 and parts[1] != "-l"):
                self.write_adb_terminal("Usage: adb devices [-l]")
                return
        elif command == "reboot":
            if len(parts) > 2 or (len(parts) == 2 and parts[1] not in {"system", "bootloader", "recovery"}):
                self.write_adb_terminal("Usage: adb reboot [system|bootloader|recovery]")
                return
            target = parts[1] if len(parts) == 2 else "system"
            if not messagebox.askyesno(
                "Confirm ADB Reboot",
                f"Send the connected Android device to: {target}?\n\n"
                "Save any open work on the phone first."
            ):
                self.write_adb_terminal("Reboot cancelled.")
                return

        self.adb_run_button.configure(state="disabled")
        Thread(target=self.adb_terminal_worker, args=(args,), daemon=True).start()

    def adb_terminal_worker(self, args):
        try:
            success, output = run_adb(*args, timeout=120)
        except Exception as error:
            success, output = False, str(error)
        self.after(0, lambda: self.finish_adb_terminal_command(success, output))

    def finish_adb_terminal_command(self, success, output):
        self.write_adb_terminal(output or ("Command completed." if success else "Command failed."))
        if not success:
            self.write_adb_terminal("ADB command failed. Check the cable, USB debugging setting, and device authorization.")
        try:
            if self.adb_run_button is not None and self.adb_run_button.winfo_exists():
                self.adb_run_button.configure(state="normal")
        except Exception:
            pass

    # -----------------------------------------
    # SAMSUNG PAGE
    # -----------------------------------------

    def show_samsung(self):
        if not self.activate_page("samsung"):
            return
        self.content.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.content,
            text="Samsung Download Tool",
            font=("Segoe UI", 30, "bold"),
            text_color="#172554"
        ).grid(row=0, column=0, padx=35, pady=(25, 5), sticky="w")

        ctk.CTkLabel(
            self.content,
            text="Odin-inspired interface powered by Heimdall",
            text_color="#64748B"
        ).grid(row=1, column=0, padx=35, pady=(0, 20), sticky="w")

        status_frame = ctk.CTkFrame(
            self.content, fg_color="#E8EEF8", corner_radius=10
        )
        status_frame.grid(row=2, column=0, padx=35, pady=10, sticky="ew")

        ctk.CTkLabel(
            status_frame,
            text="ID: COM",
            font=("Segoe UI", 17, "bold"),
            text_color="#172554"
        ).pack(anchor="w", padx=15, pady=(12, 2))

        self.samsung_status = ctk.CTkLabel(
            status_frame,
            text="No Samsung device detected",
            text_color="#B45309",
            font=("Segoe UI", 13, "bold")
        )
        self.samsung_status.pack(anchor="w", padx=15, pady=(2, 12))

        control_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        control_frame.grid(row=3, column=0, padx=35, pady=10, sticky="ew")
        control_frame.grid_columnconfigure((0, 1), weight=1)

        self.heimdall_version_button = ctk.CTkButton(
            control_frame,
            text="Check Heimdall",
            height=40,
            command=self.check_heimdall
        )
        self.heimdall_version_button.grid(
            row=0, column=0, padx=(0, 8), sticky="ew"
        )

        self.samsung_detect_button = ctk.CTkButton(
            control_frame,
            text="Detect Device",
            height=40,
            command=self.check_samsung_device
        )
        self.samsung_detect_button.grid(
            row=0, column=1, padx=(8, 0), sticky="ew"
        )

        ctk.CTkLabel(
            self.content,
            text="Firmware Slots (preview)",
            font=("Segoe UI", 17, "bold")
        ).grid(row=4, column=0, padx=35, pady=(20, 8), sticky="w")

        slots_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        slots_frame.grid(row=5, column=0, padx=35, sticky="ew")
        slots_frame.grid_columnconfigure((0, 1), weight=1)

        for index, slot in enumerate(("BL", "AP", "CP", "CSC")):
            row = index // 2
            column = index % 2
            slot_frame = ctk.CTkFrame(slots_frame, corner_radius=8)
            slot_frame.grid(
                row=row, column=column, padx=5, pady=5, sticky="ew"
            )
            ctk.CTkLabel(
                slot_frame, text=slot, font=("Segoe UI", 15, "bold")
            ).pack(anchor="w", padx=10, pady=(8, 2))
            ctk.CTkLabel(
                slot_frame,
                text="Selection will be added after package validation",
                text_color="#64748B",
                font=("Segoe UI", 10),
                wraplength=360
            ).pack(anchor="w", padx=10, pady=(0, 8))

        self.create_console(6)
        self.log("Samsung mode initialized.")
        self.log("Backend: Heimdall")
        self.log("Ready for version check and passive device detection.")

    def check_heimdall(self):
        self.heimdall_version_button.configure(state="disabled")
        self.log("Checking Heimdall version...")
        Thread(target=self.heimdall_version_worker, daemon=True).start()

    def heimdall_version_worker(self):
        try:
            success, output = get_version()
        except Exception as error:
            success, output = False, str(error)
        self.after(
            0, lambda: self.finish_heimdall_version(success, output)
        )

    def finish_heimdall_version(self, success, output):
        self.log(output or "No command output.")
        if success:
            self.log("Heimdall version check successful.")
        else:
            self.log("Heimdall version check failed.")
        try:
            self.heimdall_version_button.configure(state="normal")
        except Exception:
            pass

    def check_samsung_device(self):
        self.samsung_detect_button.configure(state="disabled")
        self.log("Checking for a Samsung Download Mode device...")
        Thread(target=self.samsung_detect_worker, daemon=True).start()

    def samsung_detect_worker(self):
        try:
            success, output = detect_device()
        except Exception as error:
            success, output = False, str(error)
        self.after(
            0, lambda: self.finish_samsung_detection(success, output)
        )

    def finish_samsung_detection(self, success, output):
        self.log(output or "No command output.")
        if success:
            self.samsung_status.configure(
                text="Samsung Download Mode device detected",
                text_color="#15803D"
            )
            self.log("Device detection successful.")
        else:
            self.samsung_status.configure(
                text="No compatible device detected",
                text_color="#B45309"
            )
            self.log("No compatible Samsung device detected.")
        try:
            self.samsung_detect_button.configure(state="normal")
        except Exception:
            pass


if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
