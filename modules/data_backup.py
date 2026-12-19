import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime

from config import BACKUP_DIR
from services.backup_service import create_backup, list_backups, restore_backup, export_database


class DataBackupFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg='#f4f6fb')
        self.backup_paths = []
        tk.Label(self, text='Data Backup & Recovery', bg='#f4f6fb', fg='#14213d',
                 font=('Segoe UI', 21, 'bold')).pack(anchor='w', pady=(0, 5))
        tk.Label(self, text='Protect your products, sales, purchases and settings with local database backups.',
                 bg='#f4f6fb', fg='#667085', font=('Segoe UI', 10)).pack(anchor='w', pady=(0, 16))

        actions = tk.Frame(self, bg='#f4f6fb')
        actions.pack(fill='x', pady=(0, 12))
        self._button(actions, 'Create Backup Now', self.backup_now, '#176b45').pack(side='left', padx=(0, 8))
        self._button(actions, 'Restore Selected Backup', self.restore_selected, '#b45309').pack(side='left', padx=8)
        self._button(actions, 'Export Database Copy', self.export_copy, '#2457a7').pack(side='left', padx=8)
        self._button(actions, 'Open Backup Folder', self.open_folder, '#475467').pack(side='left', padx=8)

        panel = tk.Frame(self, bg='white', highlightbackground='#d9e0ea', highlightthickness=1)
        panel.pack(fill='both', expand=True)
        tk.Label(panel, text='Available Backups', bg='white', fg='#14213d',
                 font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=(13, 8))
        columns = ('file', 'date', 'size')
        self.tree = ttk.Treeview(panel, columns=columns, show='headings', height=13)
        self.tree.heading('file', text='Backup file')
        self.tree.heading('date', text='Created')
        self.tree.heading('size', text='Size')
        self.tree.column('file', width=430)
        self.tree.column('date', width=180)
        self.tree.column('size', width=100, anchor='e')
        self.tree.pack(fill='both', expand=True, padx=14, pady=(0, 12))
        note = ('Important: Backups are stored on this computer in data/backups. '
                'Copy them to an external drive or secure cloud storage for protection if the computer is lost.')
        tk.Label(self, text=note, bg='#fff7e6', fg='#7a4b00', justify='left',
                 wraplength=850, padx=12, pady=10, font=('Segoe UI', 9)).pack(fill='x', pady=(12, 0))
        self.refresh_backups()

    @staticmethod
    def _button(parent, text, command, color):
        return tk.Button(parent, text=text, command=command, bg=color, fg='white',
                         activebackground=color, activeforeground='white', relief='flat',
                         padx=12, pady=9, cursor='hand2')

    def refresh_backups(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.backup_paths = list_backups()
        for index, path in enumerate(self.backup_paths):
            modified = datetime.fromtimestamp(path.stat().st_mtime).strftime('%d-%m-%Y %I:%M %p')
            size_kb = path.stat().st_size / 1024
            self.tree.insert('', 'end', iid=str(index), values=(path.name, modified, f'{size_kb:.1f} KB'))

    def backup_now(self):
        try:
            path = create_backup()
            self.refresh_backups()
            messagebox.showinfo('Backup created', f'Your SmartStock backup was created successfully:\n\n{path}')
        except Exception as exc:
            messagebox.showerror('Backup failed', str(exc))

    def restore_selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning('Select a backup', 'Please select a backup from the list first.')
            return
        path = self.backup_paths[int(selection[0])]
        confirm = messagebox.askyesno('Confirm restore',
            f'Restore SmartStock from:\n{path.name}\n\nCurrent data will be replaced. A safety backup of the current database will be created first. Continue?')
        if not confirm:
            return
        try:
            safety = restore_backup(path)
            self.refresh_backups()
            messagebox.showinfo('Restore completed',
                f'Database restored successfully.\n\nA safety copy of the previous database was saved as:\n{safety.name}\n\nClose and reopen SmartStock to refresh every screen.')
        except Exception as exc:
            messagebox.showerror('Restore failed', str(exc))

    def export_copy(self):
        destination = filedialog.asksaveasfilename(title='Export SmartStock database',
            defaultextension='.db', initialfile=f"smartstock_export_{datetime.now():%Y%m%d}.db",
            filetypes=[('SQLite database', '*.db')])
        if not destination:
            return
        try:
            export_database(destination)
            messagebox.showinfo('Export complete', f'Database copy saved to:\n{destination}')
        except Exception as exc:
            messagebox.showerror('Export failed', str(exc))

    def open_folder(self):
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(BACKUP_DIR)
        except Exception as exc:
            messagebox.showerror('Could not open folder', str(exc))
