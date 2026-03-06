#!/bin/python3

import requests
import threading
import time
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

requests.packages.urllib3.disable_warnings()


# ==================== SCANNER CLASS ====================
class DirectoryScanner:
    """Core scanning engine"""
    
    def __init__(self):
        self.headers = {"User-Agent": "Mozilla/5.0 (DirBruteforce/2.0)"}
        self.results = []
        self.stats = {
            'total': 0,
            'found': 0,
            'scanned': 0,
            'start_time': None,
            'is_running': False
        }
        self.callbacks = {
            'on_result': None,
            'on_progress': None,
            'on_error': None,
            'on_complete': None
        }
    
    def set_callback(self, event, callback):
        """Set callback functions for events"""
        if event in self.callbacks:
            self.callbacks[event] = callback
    
    def scan_url(self, url, path, extensions, status_codes):
        """Scan a single URL with multiple extensions"""
        for ext in extensions:
            if not self.stats['is_running']:
                return
            
            clean_path = path.lstrip('/')
            full_url = urljoin(url.rstrip('/') + '/', clean_path + ext)
            
            try:
                response = requests.get(
                    full_url,
                    headers=self.headers,
                    timeout=5,
                    verify=False,
                    allow_redirects=False
                )
                
                self.stats['scanned'] += 1
                
                # Calculate progress
                progress = (self.stats['scanned'] / self.stats['total']) * 100
                if self.callbacks['on_progress']:
                    self.callbacks['on_progress'](progress, self.stats)
                
                # Check if status code matches
                if response.status_code in status_codes:
                    self.stats['found'] += 1
                    result = {
                        'url': full_url,
                        'status': response.status_code,
                        'size': len(response.content),
                        'timestamp': datetime.now().strftime("%H:%M:%S")
                    }
                    self.results.append(result)
                    
                    if self.callbacks['on_result']:
                        self.callbacks['on_result'](result)
                        
            except requests.exceptions.Timeout:
                pass
            except requests.exceptions.ConnectionError as e:
                if self.callbacks['on_error']:
                    self.callbacks['on_error']("Connection error - check if target is accessible")
                self.stats['is_running'] = False
                return
            except Exception:
                pass
    
    def start_scan(self, url, wordlist, extensions, status_codes, threads):
        """Start the directory scan"""
        self.results.clear()
        self.stats['total'] = len(wordlist) * len(extensions)
        self.stats['found'] = 0
        self.stats['scanned'] = 0
        self.stats['start_time'] = time.time()
        self.stats['is_running'] = True
        
        def run():
            with ThreadPoolExecutor(max_workers=threads) as executor:
                for word in wordlist:
                    if not self.stats['is_running']:
                        break
                    executor.submit(
                        self.scan_url,
                        url,
                        word,
                        extensions,
                        status_codes
                    )
            
            self.stats['is_running'] = False
            elapsed = time.time() - self.stats['start_time']
            
            if self.callbacks['on_complete']:
                self.callbacks['on_complete'](self.stats, elapsed)
        
        threading.Thread(target=run, daemon=True).start()
    
    def stop_scan(self):
        """Stop the current scan"""
        self.stats['is_running'] = False
    
    def get_results(self):
        """Get scan results"""
        return self.results
    
    def get_stats(self):
        """Get scan statistics"""
        return self.stats.copy()


# ==================== RESULT EXPORTER CLASS ====================
class ResultExporter:
    """Handle exporting results in different formats"""
    
    @staticmethod
    def export_txt(results, filepath):
        """Export results to text file"""
        with open(filepath, "w") as f:
            f.write(f"Directory Bruteforce Results\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total found: {len(results)}\n")
            f.write("="*80 + "\n\n")
            for r in results:
                f.write(f"[{r['timestamp']}] [{r['status']}] {r['url']} ({r['size']} bytes)\n")
    
    @staticmethod
    def export_json(results, filepath):
        """Export results to JSON file"""
        with open(filepath, "w") as f:
            json.dump({
                'scan_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'total_results': len(results),
                'results': results
            }, f, indent=2)
    
    @staticmethod
    def export_html(results, filepath):
        """Export results to HTML file"""
        html_template = """<!DOCTYPE html>
<html>
<head>
    <title>Directory Bruteforce Results</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #1e1e1e; color: #fff; }}
        h1 {{ color: #00ff00; }}
        .info {{ background: #2d2d2d; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #444; }}
        th {{ background: #2d2d2d; color: #00ff00; font-weight: bold; }}
        tr:hover {{ background: #2d2d2d; }}
        .status-200 {{ color: #00ff00; font-weight: bold; }}
        .status-301, .status-302 {{ color: #ffff00; font-weight: bold; }}
        .status-403 {{ color: #ffa500; font-weight: bold; }}
        a {{ color: #00bfff; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
    </style>
</head>
<body>
    <h1>🔍 Directory Bruteforce Results</h1>
    <div class="info">
        <p><strong>Generated:</strong> {date}</p>
        <p><strong>Total Results:</strong> {total}</p>
    </div>
    <table>
        <tr>
            <th>Time</th>
            <th>Status</th>
            <th>URL</th>
            <th>Size</th>
        </tr>
{rows}
    </table>
</body>
</html>"""
        
        rows = ""
        for r in results:
            rows += f"""        <tr>
            <td>{r['timestamp']}</td>
            <td class="status-{r['status']}">{r['status']}</td>
            <td><a href="{r['url']}" target="_blank">{r['url']}</a></td>
            <td>{r['size']} bytes</td>
        </tr>
"""
        
        html_content = html_template.format(
            date=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            total=len(results),
            rows=rows
        )
        
        with open(filepath, "w") as f:
            f.write(html_content)
    
    @staticmethod
    def export_csv(results, filepath):
        """Export results to CSV file"""
        import csv
        with open(filepath, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Timestamp', 'Status Code', 'URL', 'Size (bytes)'])
            for r in results:
                writer.writerow([r['timestamp'], r['status'], r['url'], r['size']])


# ==================== CONFIG VALIDATOR CLASS ====================
class ConfigValidator:
    """Validate scan configuration"""
    
    @staticmethod
    def validate_url(url):
        """Validate target URL"""
        if not url:
            return False, "Please enter a target URL"
        if not url.startswith(("http://", "https://")):
            return False, "URL must start with http:// or https://"
        return True, None
    
    @staticmethod
    def validate_wordlist(filepath):
        """Validate and read wordlist file"""
        if not filepath:
            return False, "Please select a wordlist", None
        
        try:
            with open(filepath, "r", encoding='utf-8', errors='ignore') as f:
                words = [line.strip() for line in f if line.strip()]
            if not words:
                return False, "Wordlist is empty", None
            return True, None, words
        except FileNotFoundError:
            return False, "Wordlist file not found", None
        except Exception as e:
            return False, f"Error reading wordlist: {str(e)}", None
    
    @staticmethod
    def validate_threads(threads_str):
        """Validate thread count"""
        try:
            threads = int(threads_str)
            if threads < 1 or threads > 100:
                return False, "Threads must be between 1 and 100", None
            return True, None, threads
        except ValueError:
            return False, "Invalid thread count", None
    
    @staticmethod
    def parse_extensions(ext_input):
        """Parse extension input"""
        extensions = [""]
        if ext_input:
            extensions += [
                "." + e.strip().lstrip('.')
                for e in ext_input.split(",")
                if e.strip()
            ]
        return extensions
    
    @staticmethod
    def parse_status_codes(status_input):
        """Parse status codes"""
        if not status_input:
            return True, None, [200, 301, 302, 403]
        
        try:
            codes = [
                int(code.strip())
                for code in status_input.split(",")
                if code.strip()
            ]
            return True, None, codes
        except ValueError:
            return False, "Invalid status codes format", None


# ==================== GUI APPLICATION CLASS ====================
class DirectoryBruteforceGUI:
    """Main GUI application"""
    
    def __init__(self, root):
        self.root = root
        self.scanner = DirectoryScanner()
        self.exporter = ResultExporter()
        self.validator = ConfigValidator()
        
        self.setup_window()
        self.create_widgets()
        self.setup_callbacks()
        
    def setup_window(self):
        """Configure main window"""
        self.root.title("Advanced Directory Bruteforcer v2.0")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        self.root.configure(bg="#2b2b2b")
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TLabel', background='#2b2b2b', foreground='#ffffff')
        style.configure('TButton', background='#404040', foreground='#ffffff')
    
    def create_widgets(self):
        """Create all GUI widgets"""
        # Main frame
        self.main_frame = tk.Frame(self.root, bg="#2b2b2b")
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self._create_input_section()
        self._create_progress_section()
        self._create_button_section()
        self._create_output_section()
        self._create_status_bar()
        
        # Configure grid weights
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(9, weight=1)
    
    def _create_input_section(self):
        """Create input fields section"""
        row = 0
        
        # Target URL
        self._create_label_entry(
            row, "Target URL:", "url_entry", "http://", width=60
        )
        row += 1
        
        # Wordlist
        tk.Label(
            self.main_frame, text="Wordlist:",
            bg="#2b2b2b", fg="#ffffff", font=("Arial", 10, "bold")
        ).grid(row=row, column=0, sticky='w', pady=5)
        
        self.wordlist_entry = tk.Entry(
            self.main_frame, width=50,
            bg="#404040", fg="#ffffff", insertbackground='white'
        )
        self.wordlist_entry.grid(row=row, column=1, sticky='ew', pady=5, padx=5)
        
        browse_btn = tk.Button(
            self.main_frame, text="Browse",
            command=self.browse_wordlist,
            bg="#404040", fg="#ffffff", cursor="hand2"
        )
        browse_btn.grid(row=row, column=2, pady=5, padx=5)
        row += 1
        
        # Threads
        self._create_label_entry(row, "Threads:", "threads_entry", "20", width=10)
        row += 1
        
        # Extensions
        self._create_label_entry(
            row, "Extensions:", "ext_entry",
            "php,html,txt,js,asp,aspx", width=40,
            hint="(comma-separated)"
        )
        row += 1
        
        # Status Codes
        self._create_label_entry(
            row, "Status Codes:", "status_entry",
            "200,301,302,403", width=40,
            hint="(comma-separated)"
        )
    
    def _create_label_entry(self, row, label_text, entry_name, default_value, width=40, hint=None):
        """Helper to create label-entry pair"""
        tk.Label(
            self.main_frame, text=label_text,
            bg="#2b2b2b", fg="#ffffff", font=("Arial", 10, "bold")
        ).grid(row=row, column=0, sticky='w', pady=5)
        
        entry = tk.Entry(
            self.main_frame, width=width,
            bg="#404040", fg="#ffffff", insertbackground='white'
        )
        entry.grid(row=row, column=1, sticky='ew' if width > 20 else 'w', pady=5, padx=5)
        entry.insert(0, default_value)
        setattr(self, entry_name, entry)
        
        if hint:
            tk.Label(
                self.main_frame, text=hint,
                bg="#2b2b2b", fg="#888888", font=("Arial", 8)
            ).grid(row=row, column=2, sticky='w', pady=5)
    
    def _create_progress_section(self):
        """Create progress bar and stats"""
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            self.main_frame,
            variable=self.progress_var,
            maximum=100,
            length=400
        )
        self.progress_bar.grid(row=5, column=0, columnspan=3, sticky='ew', pady=10, padx=5)
        
        # Stats label
        self.stats_label = tk.Label(
            self.main_frame,
            text="Found: 0 | Scanned: 0/0 | Time: 00:00",
            bg="#2b2b2b", fg="#00ff00", font=("Arial", 10)
        )
        self.stats_label.grid(row=6, column=0, columnspan=3, pady=5)
    
    def _create_button_section(self):
        """Create control buttons"""
        button_frame = tk.Frame(self.main_frame, bg="#2b2b2b")
        button_frame.grid(row=7, column=0, columnspan=3, pady=10)
        
        # Start button
        self.start_btn = tk.Button(
            button_frame, text="▶ Start Scan",
            width=15, bg="#00aa00", fg="#ffffff",
            font=("Arial", 10, "bold"),
            cursor="hand2",
            command=self.start_scan
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        # Stop button
        self.stop_btn = tk.Button(
            button_frame, text="⬛ Stop Scan",
            width=15, bg="#aa0000", fg="#ffffff",
            font=("Arial", 10, "bold"),
            state='disabled', cursor="hand2",
            command=self.stop_scan
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # Save format options
        self.format_var = tk.StringVar(value="txt")
        tk.Label(button_frame, text="Format:", bg="#2b2b2b", fg="#ffffff").pack(
            side=tk.LEFT, padx=5
        )
        
        for fmt in ["TXT", "JSON", "HTML", "CSV"]:
            tk.Radiobutton(
                button_frame, text=fmt,
                variable=self.format_var,
                value=fmt.lower(),
                bg="#2b2b2b", fg="#ffffff",
                selectcolor="#404040"
            ).pack(side=tk.LEFT)
        
        # Save button
        save_btn = tk.Button(
            button_frame, text="💾 Save Results",
            width=15, bg="#0066cc", fg="#ffffff",
            font=("Arial", 10, "bold"),
            cursor="hand2",
            command=self.save_results
        )
        save_btn.pack(side=tk.LEFT, padx=5)
    
    def _create_output_section(self):
        """Create output text box"""
        tk.Label(
            self.main_frame, text="Scan Results:",
            bg="#2b2b2b", fg="#ffffff", font=("Arial", 10, "bold")
        ).grid(row=8, column=0, columnspan=3, sticky='w', pady=(10, 5))
        
        self.output_box = scrolledtext.ScrolledText(
            self.main_frame, height=20,
            bg="#1a1a1a", fg="#00ff00",
            font=("Consolas", 9),
            insertbackground='white'
        )
        self.output_box.grid(row=9, column=0, columnspan=3, sticky='nsew', pady=5)
        
        # Configure text tags for colors
        self.output_box.tag_config("green", foreground="#00ff00")
        self.output_box.tag_config("yellow", foreground="#ffff00")
        self.output_box.tag_config("orange", foreground="#ffa500")
        self.output_box.tag_config("error", foreground="#ff0000")
        self.output_box.tag_config("info", foreground="#00bfff")
    
    def _create_status_bar(self):
        """Create status bar"""
        self.status_bar = tk.Label(
            self.root, text="Ready to scan",
            bd=1, relief=tk.SUNKEN, anchor=tk.W,
            bg="#1a1a1a", fg="#00ff00", font=("Arial", 9)
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def setup_callbacks(self):
        """Setup scanner callbacks"""
        self.scanner.set_callback('on_result', self.on_result_found)
        self.scanner.set_callback('on_progress', self.on_progress_update)
        self.scanner.set_callback('on_error', self.on_error)
        self.scanner.set_callback('on_complete', self.on_scan_complete)
    
    def browse_wordlist(self):
        """Open file browser for wordlist"""
        file = filedialog.askopenfilename(
            title="Select Wordlist",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if file:
            self.wordlist_entry.delete(0, tk.END)
            self.wordlist_entry.insert(0, file)
    
    def start_scan(self):
        """Start the scan process"""
        # Clear output
        self.output_box.delete(1.0, tk.END)
        
        # Validate inputs
        url = self.url_entry.get().strip()
        valid, error = self.validator.validate_url(url)
        if not valid:
            messagebox.showerror("Error", error)
            return
        
        wordlist_path = self.wordlist_entry.get().strip()
        valid, error, wordlist = self.validator.validate_wordlist(wordlist_path)
        if not valid:
            messagebox.showerror("Error", error)
            return
        
        threads_str = self.threads_entry.get().strip()
        valid, error, threads = self.validator.validate_threads(threads_str)
        if not valid:
            messagebox.showerror("Error", error)
            return
        
        extensions = self.validator.parse_extensions(self.ext_entry.get().strip())
        
        status_input = self.status_entry.get().strip()
        valid, error, status_codes = self.validator.parse_status_codes(status_input)
        if not valid:
            messagebox.showerror("Error", error)
            return
        
        # Update UI
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.progress_var.set(0)
        
        # Display scan info
        self.output_box.insert(tk.END, "="*80 + "\n", "info")
        self.output_box.insert(tk.END, f"[*] Target: {url}\n", "info")
        self.output_box.insert(tk.END, f"[*] Wordlist: {len(wordlist)} words\n", "info")
        self.output_box.insert(tk.END, f"[*] Extensions: {', '.join(extensions) if len(extensions) > 1 else 'None'}\n", "info")
        self.output_box.insert(tk.END, f"[*] Status codes: {', '.join(map(str, status_codes))}\n", "info")
        self.output_box.insert(tk.END, f"[*] Threads: {threads}\n", "info")
        self.output_box.insert(tk.END, f"[*] Total requests: {len(wordlist) * len(extensions)}\n", "info")
        self.output_box.insert(tk.END, "="*80 + "\n\n", "info")
        
        # Start stats updater
        self.update_stats_loop()
        
        # Start scan
        self.scanner.start_scan(url, wordlist, extensions, status_codes, threads)
        self.status_bar.config(text="Scanning in progress...")
    
    def stop_scan(self):
        """Stop the current scan"""
        self.scanner.stop_scan()
        self.output_box.insert(tk.END, "\n[!] Scan stopped by user\n", "error")
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.status_bar.config(text="Scan stopped")
    
    def save_results(self):
        """Save scan results"""
        results = self.scanner.get_results()
        if not results:
            messagebox.showinfo("Info", "No results to save")
            return
        
        format_type = self.format_var.get()
        extensions_map = {
            'txt': ('Text files', '*.txt'),
            'json': ('JSON files', '*.json'),
            'html': ('HTML files', '*.html'),
            'csv': ('CSV files', '*.csv')
        }
        
        file_desc, file_ext = extensions_map[format_type]
        filepath = filedialog.asksaveasfilename(
            defaultextension=file_ext.replace('*', ''),
            filetypes=[(file_desc, file_ext), ("All files", "*.*")]
        )
        
        if filepath:
            try:
                export_methods = {
                    'txt': self.exporter.export_txt,
                    'json': self.exporter.export_json,
                    'html': self.exporter.export_html,
                    'csv': self.exporter.export_csv
                }
                export_methods[format_type](results, filepath)
                messagebox.showinfo("Success", f"Results saved to {filepath}")
                self.status_bar.config(text=f"Results saved to {filepath}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {str(e)}")
    
    def on_result_found(self, result):
        """Callback when a result is found"""
        # Determine color based on status
        color_map = {
            200: "green",
            301: "yellow",
            302: "yellow",
            403: "orange"
        }
        color = color_map.get(result['status'], "green")
        
        result_text = f"[{result['timestamp']}] [{result['status']}] {result['url']} (Size: {result['size']} bytes)\n"
        self.output_box.insert(tk.END, result_text, color)
        self.output_box.see(tk.END)
    
    def on_progress_update(self, progress, stats):
        """Callback for progress updates"""
        self.progress_var.set(progress)
    
    def on_error(self, error_msg):
        """Callback for errors"""
        self.output_box.insert(tk.END, f"\n[!] Error: {error_msg}\n", "error")
        self.status_bar.config(text=f"Error: {error_msg}")
    
    def on_scan_complete(self, stats, elapsed):
        """Callback when scan is complete"""
        mins, secs = divmod(int(elapsed), 60)
        self.output_box.insert(tk.END, "\n" + "="*80 + "\n", "info")
        self.output_box.insert(tk.END, f"[✔] Scan completed!\n", "green")
        self.output_box.insert(tk.END, f"[*] Total found: {stats['found']}\n", "info")
        self.output_box.insert(tk.END, f"[*] Time elapsed: {mins:02d}:{secs:02d}\n", "info")
        self.output_box.insert(tk.END, "="*80 + "\n", "info")
        
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.progress_var.set(100)
        self.status_bar.config(text=f"Scan complete - Found {stats['found']} results")
    
    def update_stats_loop(self):
        """Update statistics display in real-time"""
        def update():
            stats = self.scanner.get_stats()
            if stats['is_running']:
                elapsed = time.time() - stats['start_time']
                mins, secs = divmod(int(elapsed), 60)
                stats_text = f"Found: {stats['found']} | Scanned: {stats['scanned']}/{stats['total']} | Time: {mins:02d}:{secs:02d}"
                self.stats_label.config(text=stats_text)
                self.root.after(500, update)
        
        update()


# ==================== MAIN ====================
def main():
    """Main entry point"""
    root = tk.Tk()
    app = DirectoryBruteforceGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()