import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

DB_FILE = "construction_site.db"

PREFILLED_RENTED = ["प्लेट", "शिखंजे", "जॅक", "स्पॅन", "छोटे मशीन"]
PREFILLED_PURCHASED = ["Plywood", "फळी आणि पट्टी", "बांबू"]


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS rented (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material TEXT NOT NULL,
            site TEXT NOT NULL,
            rate REAL DEFAULT 0,
            qty REAL DEFAULT 1,
            date_taken TEXT,
            date_return TEXT,
            status TEXT DEFAULT 'चालू'
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS purchased (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material TEXT NOT NULL,
            site TEXT NOT NULL,
            qty REAL DEFAULT 1,
            date_bought TEXT,
            unit_price REAL DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS workers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT DEFAULT 'कामगार',
            site TEXT NOT NULL,
            wage REAL DEFAULT 0,
            present INTEGER DEFAULT 1
        )
    """)
    for default_site in ["स्टोअर रूम", "कोल्हापूर साईट", "पुणे साईट"]:
        cur.execute("INSERT OR IGNORE INTO sites (name) VALUES (?)", (default_site,))
    conn.commit()
    conn.close()


class ConstructionApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("बांधकाम साईट व्यवस्थापन (Offline SQLite)")
        self.geometry("1080x680")
        self.configure(bg="#f4f6f9")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TNotebook.Tab", font=("Nirmala UI", 11, "bold"), padding=[14, 8])
        style.configure("Treeview.Heading", font=("Nirmala UI", 10, "bold"))
        style.configure("Treeview", font=("Nirmala UI", 10), rowheight=26)

        self._build_header()
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        self.tab_rented = ttk.Frame(self.notebook)
        self.tab_purchased = ttk.Frame(self.notebook)
        self.tab_site = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_rented, text="1. भाड्याचे सामान")
        self.notebook.add(self.tab_purchased, text="2. विकत घेतलेले सामान")
        self.notebook.add(self.tab_site, text="3. साईट व कामगार")

        self._build_rented_tab()
        self._build_purchased_tab()
        self._build_site_tab()
        self.refresh_all()

    def get_sites(self):
        conn = sqlite3.connect(DB_FILE)
        rows = [r[0] for r in conn.execute("SELECT name FROM sites ORDER BY id").fetchall()]
        conn.close()
        return rows

    def _build_header(self):
        top = tk.Frame(self, bg="#1e293b", padx=14, pady=10)
        top.pack(fill="x")

        tk.Label(
            top,
            text="बांधकाम साईट व्यवस्थापन",
            font=("Nirmala UI", 15, "bold"),
            fg="white",
            bg="#1e293b",
        ).pack(side="left")

        right = tk.Frame(top, bg="#1e293b")
        right.pack(side="right")

        tk.Label(right, text="साईट निवडा:", font=("Nirmala UI", 10), fg="#cbd5e1", bg="#1e293b").pack(side="left", padx=(0, 6))
        self.site_filter_var = tk.StringVar(value="सर्व साईट्स")
        self.site_filter_cb = ttk.Combobox(right, textvariable=self.site_filter_var, state="readonly", width=18)
        self.site_filter_cb.pack(side="left", padx=(0, 10))
        self.site_filter_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_all())

        tk.Button(right, text="+ नवीन साईट", bg="#2563eb", fg="white", relief="flat", padx=10, command=self.add_site_dialog).pack(side="left", padx=4)
        tk.Button(right, text="साईट डिलीट", bg="#dc2626", fg="white", relief="flat", padx=10, command=self.delete_selected_site).pack(side="left", padx=4)

    def add_site_dialog(self):
        win = tk.Toplevel(self)
        win.title("नवीन साईट जोडा")
        win.geometry("300x130")
        tk.Label(win, text="साईटचे नाव:", font=("Nirmala UI", 10)).pack(pady=(14, 4))
        entry = tk.Entry(win, font=("Nirmala UI", 11), width=26)
        entry.pack(pady=4)
        entry.focus()

        def save():
            name = entry.get().strip()
            if not name:
                return
            conn = sqlite3.connect(DB_FILE)
            try:
                conn.execute("INSERT INTO sites (name) VALUES (?)", (name,))
                conn.commit()
            except sqlite3.IntegrityError:
                messagebox.showwarning("सूचना", "ही साईट आधीच अस्तित्वात आहे.")
            conn.close()
            win.destroy()
            self.refresh_all()

        tk.Button(win, text="जतन करा", bg="#16a34a", fg="white", relief="flat", padx=16, command=save).pack(pady=8)

    def delete_selected_site(self):
        sel = self.site_filter_var.get()
        if sel in ("सर्व साईट्स", "स्टोअर रूम"):
            messagebox.showinfo("सूचना", "डिलीट करण्यासाठी वरून विशिष्ट साईट निवडा ('स्टोअर रूम' डिलीट करता येत नाही).")
            return
        if not messagebox.askyesno("खात्री करा", f"'{sel}' ही साईट आणि त्यावरील नोंदी डिलीट करायच्या का?"):
            return
        conn = sqlite3.connect(DB_FILE)
        conn.execute("DELETE FROM sites WHERE name=?", (sel,))
        conn.execute("DELETE FROM rented WHERE site=?", (sel,))
        conn.execute("DELETE FROM purchased WHERE site=?", (sel,))
        conn.execute("DELETE FROM workers WHERE site=?", (sel,))
        conn.commit()
        conn.close()
        self.site_filter_var.set("सर्व साईट्स")
        self.refresh_all()

    def _build_rented_tab(self):
        form = ttk.LabelFrame(self.tab_rented, text="नवीन भाड्याचे सामान जोडा", padding=10)
        form.pack(fill="x", padx=10, pady=8)

        self.r_mat = tk.StringVar(value=PREFILLED_RENTED[0])
        self.r_site = tk.StringVar(value="स्टोअर रूम")
        self.r_rate = tk.StringVar(value="0")
        self.r_qty = tk.StringVar(value="1")
        self.r_taken = tk.StringVar(value=str(date.today()))
        self.r_return = tk.StringVar(value="")

        ttk.Label(form, text="मटेरियल:").grid(row=0, column=0, sticky="w", padx=4)
        ttk.Combobox(form, textvariable=self.r_mat, values=PREFILLED_RENTED, width=16).grid(row=0, column=1, padx=4)

        ttk.Label(form, text="लोकेशन:").grid(row=0, column=2, sticky="w", padx=4)
        self.r_site_cb = ttk.Combobox(form, textvariable=self.r_site, state="readonly", width=15)
        self.r_site_cb.grid(row=0, column=3, padx=4)

        ttk.Label(form, text="भाडे दर (₹):").grid(row=0, column=4, sticky="w", padx=4)
        ttk.Entry(form, textvariable=self.r_rate, width=10).grid(row=0, column=5, padx=4)

        ttk.Label(form, text="संख्या:").grid(row=0, column=6, sticky="w", padx=4)
        ttk.Entry(form, textvariable=self.r_qty, width=8).grid(row=0, column=7, padx=4)

        ttk.Label(form, text="घेतल्याची तारीख:").grid(row=1, column=0, sticky="w", padx=4, pady=6)
        ttk.Entry(form, textvariable=self.r_taken, width=16).grid(row=1, column=1, padx=4, pady=6)

        ttk.Label(form, text="परत तारीख:").grid(row=1, column=2, sticky="w", padx=4, pady=6)
        ttk.Entry(form, textvariable=self.r_return, width=15).grid(row=1, column=3, padx=4, pady=6)

        tk.Button(form, text="+ जोडा", bg="#2563eb", fg="white", relief="flat", padx=16, command=self.add_rented).grid(row=1, column=6, columnspan=2, sticky="ew", padx=4)

        cols = ("id", "material", "site", "qty", "rate", "total", "taken", "returned", "status")
        self.rented_tree = ttk.Treeview(self.tab_rented, columns=cols, show="headings")
        headers = [
            ("id", "ID", 45), ("material", "मटेरियल", 130), ("site", "लोकेशन", 130),
            ("qty", "संख्या", 70), ("rate", "दर (₹)", 80), ("total", "रक्कम (₹)", 95),
            ("taken", "घेतले", 105), ("returned", "परत तारीख", 105), ("status", "स्थिती", 90)
        ]
        for c, h, w in headers:
            self.rented_tree.heading(c, text=h)
            self.rented_tree.column(c, width=w, anchor="center")
        self.rented_tree.pack(fill="both", expand=True, padx=10, pady=4)

        btns = tk.Frame(self.tab_rented)
        btns.pack(fill="x", padx=10, pady=6)
        tk.Button(btns, text="परत केले / चालू करा", bg="#f59e0b", fg="white", relief="flat", padx=12, command=self.toggle_rented_status).pack(side="left", padx=4)
        tk.Button(btns, text="निवडलेली नोंद डिलीट करा", bg="#dc2626", fg="white", relief="flat", padx=12, command=self.delete_rented).pack(side="left", padx=4)
        tk.Button(btns, text="परत केलेले सर्व डिलीट करा", bg="#7f1d1d", fg="white", relief="flat", padx=12, command=self.clear_returned_rented).pack(side="left", padx=4)

    def add_rented(self):
        try:
            rate = float(self.r_rate.get() or 0)
            qty = float(self.r_qty.get() or 1)
        except ValueError:
            messagebox.showerror("चूक", "दर आणि संख्या योग्य अंकात टाका.")
            return
        mat = self.r_mat.get().strip()
        if not mat:
            return
        conn = sqlite3.connect(DB_FILE)
        conn.execute(
            "INSERT INTO rented (material, site, rate, qty, date_taken, date_return, status) VALUES (?, ?, ?, ?, ?, ?, 'चालू')",
            (mat, self.r_site.get(), rate, qty, self.r_taken.get().strip(), self.r_return.get().strip()),
        )
        conn.commit()
        conn.close()
        self.refresh_all()

    def toggle_rented_status(self):
        sel = self.rented_tree.selection()
        if not sel:
            return
        row_id = self.rented_tree.item(sel[0])["values"][0]
        conn = sqlite3.connect(DB_FILE)
        cur_status = conn.execute("SELECT status FROM rented WHERE id=?", (row_id,)).fetchone()[0]
        new_status = "परत केले" if cur_status == "चालू" else "चालू"
        conn.execute("UPDATE rented SET status=? WHERE id=?", (new_status, row_id))
        conn.commit()
        conn.close()
        self.refresh_all()

    def delete_rented(self):
        sel = self.rented_tree.selection()
        if not sel:
            return
        row_id = self.rented_tree.item(sel[0])["values"][0]
        conn = sqlite3.connect(DB_FILE)
        conn.execute("DELETE FROM rented WHERE id=?", (row_id,))
        conn.commit()
        conn.close()
        self.refresh_all()

    def clear_returned_rented(self):
        if not messagebox.askyesno("खात्री करा", "सर्व 'परत केले' नोंदी डिलीट करायच्या का?"):
            return
        conn = sqlite3.connect(DB_FILE)
        conn.execute("DELETE FROM rented WHERE status='परत केले'")
        conn.commit()
        conn.close()
        self.refresh_all()

    def _build_purchased_tab(self):
        form = ttk.LabelFrame(self.tab_purchased, text="नवीन विकत घेतलेले सामान जोडा", padding=10)
        form.pack(fill="x", padx=10, pady=8)

        self.p_mat = tk.StringVar(value=PREFILLED_PURCHASED[0])
        self.p_site = tk.StringVar(value="स्टोअर रूम")
        self.p_qty = tk.StringVar(value="1")
        self.p_price = tk.StringVar(value="0")
        self.p_date = tk.StringVar(value=str(date.today()))

        ttk.Label(form, text="मटेरियल:").grid(row=0, column=0, padx=4)
        ttk.Combobox(form, textvariable=self.p_mat, values=PREFILLED_PURCHASED, width=16).grid(row=0, column=1, padx=4)

        ttk.Label(form, text="लोकेशन:").grid(row=0, column=2, padx=4)
        self.p_site_cb = ttk.Combobox(form, textvariable=self.p_site, state="readonly", width=15)
        self.p_site_cb.grid(row=0, column=3, padx=4)

        ttk.Label(form, text="संख्या:").grid(row=0, column=4, padx=4)
        ttk.Entry(form, textvariable=self.p_qty, width=8).grid(row=0, column=5, padx=4)

        ttk.Label(form, text="एकाची किंमत (₹):").grid(row=0, column=6, padx=4)
        ttk.Entry(form, textvariable=self.p_price, width=10).grid(row=0, column=7, padx=4)

        ttk.Label(form, text="तारीख:").grid(row=1, column=0, padx=4, pady=6)
        ttk.Entry(form, textvariable=self.p_date, width=16).grid(row=1, column=1, padx=4, pady=6)

        tk.Button(form, text="+ जोडा", bg="#16a34a", fg="white", relief="flat", padx=16, command=self.add_purchased).grid(row=1, column=6, columnspan=2, sticky="ew", padx=4)

        cols = ("id", "material", "site", "qty", "unit_price", "total", "date")
        self.purchased_tree = ttk.Treeview(self.tab_purchased, columns=cols, show="headings")
        headers = [
            ("id", "ID", 50), ("material", "मटेरियल", 180), ("site", "लोकेशन", 140),
            ("qty", "संख्या", 90), ("unit_price", "एकाची किंमत (₹)", 120),
            ("total", "एकूण किंमत (₹)", 120), ("date", "तारीख", 120)
        ]
        for c, h, w in headers:
            self.purchased_tree.heading(c, text=h)
            self.purchased_tree.column(c, width=w, anchor="center")
        self.purchased_tree.pack(fill="both", expand=True, padx=10, pady=4)

        bottom = tk.Frame(self.tab_purchased)
        bottom.pack(fill="x", padx=10, pady=6)
        tk.Button(bottom, text="निवडलेली नोंद डिलीट करा", bg="#dc2626", fg="white", relief="flat", padx=12, command=self.delete_purchased).pack(side="left")
        self.total_invest_lbl = tk.Label(bottom, text="एकूण गुंतवणूक: ₹0.00", font=("Nirmala UI", 12, "bold"), fg="#0f766e")
        self.total_invest_lbl.pack(side="right")

    def add_purchased(self):
        try:
            qty = float(self.p_qty.get() or 1)
            price = float(self.p_price.get() or 0)
        except ValueError:
            messagebox.showerror("चूक", "संख्या आणि किंमत योग्य अंकात टाका.")
            return
        mat = self.p_mat.get().strip()
        if not mat:
            return
        conn = sqlite3.connect(DB_FILE)
        conn.execute(
            "INSERT INTO purchased (material, site, qty, date_bought, unit_price) VALUES (?, ?, ?, ?, ?)",
            (mat, self.p_site.get(), qty, self.p_date.get().strip(), price),
        )
        conn.commit()
        conn.close()
        self.refresh_all()

    def delete_purchased(self):
        sel = self.purchased_tree.selection()
        if not sel:
            return
        row_id = self.purchased_tree.item(sel[0])["values"][0]
        conn = sqlite3.connect(DB_FILE)
        conn.execute("DELETE FROM purchased WHERE id=?", (row_id,))
        conn.commit()
        conn.close()
        self.refresh_all()

    def _build_site_tab(self):
        form = ttk.LabelFrame(self.tab_site, text="कामगार जोडा", padding=10)
        form.pack(fill="x", padx=10, pady=8)

        self.w_name = tk.StringVar()
        self.w_role = tk.StringVar(value="मजूर")
        self.w_site = tk.StringVar(value="कोल्हापूर साईट")
        self.w_wage = tk.StringVar(value="500")

        ttk.Label(form, text="नाव:").grid(row=0, column=0, padx=4)
        ttk.Entry(form, textvariable=self.w_name, width=18).grid(row=0, column=1, padx=4)
        ttk.Label(form, text="काम:").grid(row=0, column=2, padx=4)
        ttk.Entry(form, textvariable=self.w_role, width=14).grid(row=0, column=3, padx=4)
        ttk.Label(form, text="साईट:").grid(row=0, column=4, padx=4)
        self.w_site_cb = ttk.Combobox(form, textvariable=self.w_site, state="readonly", width=15)
        self.w_site_cb.grid(row=0, column=5, padx=4)
        ttk.Label(form, text="रोजंदारी (₹):").grid(row=0, column=6, padx=4)
        ttk.Entry(form, textvariable=self.w_wage, width=10).grid(row=0, column=7, padx=4)
        tk.Button(form, text="+ जोडा", bg="#2563eb", fg="white", relief="flat", padx=14, command=self.add_worker).grid(row=0, column=8, padx=6)

        cols = ("id", "name", "role", "site", "wage", "status")
        self.worker_tree = ttk.Treeview(self.tab_site, columns=cols, show="headings", height=9)
        for c, h, w in [
            ("id", "ID", 50), ("name", "कामगाराचे नाव", 180), ("role", "काम", 120),
            ("site", "साईट", 140), ("wage", "रोजंदारी (₹)", 110), ("status", "हजेरी", 100)
        ]:
            self.worker_tree.heading(c, text=h)
            self.worker_tree.column(c, width=w, anchor="center")
        self.worker_tree.pack(fill="both", expand=True, padx=10, pady=4)

        wbtns = tk.Frame(self.tab_site)
        wbtns.pack(fill="x", padx=10, pady=4)
        tk.Button(wbtns, text="हजेरी बदला (उपस्थित/अनुपस्थित)", bg="#0284c7", fg="white", relief="flat", padx=12, command=self.toggle_worker).pack(side="left", padx=4)
        tk.Button(wbtns, text="कामगार डिलीट करा", bg="#dc2626", fg="white", relief="flat", padx=12, command=self.delete_worker).pack(side="left", padx=4)
        self.worker_count_lbl = tk.Label(wbtns, text="एकूण कामगार: 0", font=("Nirmala UI", 11, "bold"))
        self.worker_count_lbl.pack(side="right")

    def add_worker(self):
        name = self.w_name.get().strip()
        if not name:
            return
        try:
            wage = float(self.w_wage.get() or 0)
        except ValueError:
            wage = 0
        conn = sqlite3.connect(DB_FILE)
        conn.execute(
            "INSERT INTO workers (name, role, site, wage, present) VALUES (?, ?, ?, ?, 1)",
            (name, self.w_role.get().strip(), self.w_site.get(), wage),
        )
        conn.commit()
        conn.close()
        self.w_name.set("")
        self.refresh_all()

    def toggle_worker(self):
        sel = self.worker_tree.selection()
        if not sel:
            return
        row_id = self.worker_tree.item(sel[0])["values"][0]
        conn = sqlite3.connect(DB_FILE)
        cur_p = conn.execute("SELECT present FROM workers WHERE id=?", (row_id,)).fetchone()[0]
        conn.execute("UPDATE workers SET present=? WHERE id=?", (0 if cur_p else 1, row_id))
        conn.commit()
        conn.close()
        self.refresh_all()

    def delete_worker(self):
        sel = self.worker_tree.selection()
        if not sel:
            return
        row_id = self.worker_tree.item(sel[0])["values"][0]
        conn = sqlite3.connect(DB_FILE)
        conn.execute("DELETE FROM workers WHERE id=?", (row_id,))
        conn.commit()
        conn.close()
        self.refresh_all()

    def refresh_all(self):
        sites = self.get_sites()
        self.site_filter_cb["values"] = ["सर्व साईट्स"] + sites
        self.r_site_cb["values"] = sites
        self.p_site_cb["values"] = sites
        self.w_site_cb["values"] = sites
        if self.r_site.get() not in sites and sites:
            self.r_site.set(sites[0])
        if self.p_site.get() not in sites and sites:
            self.p_site.set(sites[0])
        if self.w_site.get() not in sites and sites:
            self.w_site.set(sites[0])

        sf = self.site_filter_var.get()
        conn = sqlite3.connect(DB_FILE)

        self.rented_tree.delete(*self.rented_tree.get_children())
        q_r = "SELECT id, material, site, qty, rate, date_taken, date_return, status FROM rented"
        args = ()
        if sf != "सर्व साईट्स":
            q_r += " WHERE site=?"
            args = (sf,)
        for r in conn.execute(q_r, args).fetchall():
            rid, mat, site, qty, rate, dt, dr, st = r
            self.rented_tree.insert("", "end", values=(rid, mat, site, qty, f"{rate:.2f}", f"{qty*rate:.2f}", dt, dr, st))

        self.purchased_tree.delete(*self.purchased_tree.get_children())
        q_p = "SELECT id, material, site, qty, unit_price, date_bought FROM purchased"
        total_inv = 0.0
        for r in conn.execute(q_p, args).fetchall():
            pid, mat, site, qty, up, db = r
            tot = qty * up
            total_inv += tot
            self.purchased_tree.insert("", "end", values=(pid, mat, site, qty, f"{up:.2f}", f"{tot:.2f}", db))
        self.total_invest_lbl.config(text=f"एकूण गुंतवणूक: ₹{total_inv:,.2f}")

        self.worker_tree.delete(*self.worker_tree.get_children())
        q_w = "SELECT id, name, role, site, wage, present FROM workers"
        w_rows = conn.execute(q_w, args).fetchall()
        for r in w_rows:
            wid, name, role, site, wage, pres = r
            self.worker_tree.insert("", "end", values=(wid, name, role, site, f"{wage:.2f}", "उपस्थित" if pres else "अनुपस्थित"))
        self.worker_count_lbl.config(text=f"एकूण कामगार: {len(w_rows)}")

        conn.close()


if __name__ == "__main__":
    init_db()
    app = ConstructionApp()
    app.mainloop()
