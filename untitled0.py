# -*- coding: utf-8 -*-
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry
from datetime import datetime, date
import os

DB_NAME = "library.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            quantity INTEGER NOT NULL
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS borrowed_books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            book_id INTEGER,
            borrow_date TEXT,
            return_date TEXT,
            fine REAL DEFAULT 0,
            FOREIGN KEY(book_id) REFERENCES books(id)
        )
    ''')

    c.execute("SELECT COUNT(*) FROM books")
    if c.fetchone()[0] == 0:
        sample_books = [
            ("The Great Gatsby", 4),
            ("To Kill a Mockingbird", 3),
            ("1984", 5),
            ("Pride and Prejudice", 2),
            ("Moby Dick", 3)
        ]
        c.executemany("INSERT INTO books (title, quantity) VALUES (?, ?)", sample_books)

    c.execute("SELECT COUNT(*) FROM borrowed_books")
    if c.fetchone()[0] == 0:
        sample_borrowed = [
            ("Alice", 1, "10/20/25", "10/25/25", 0),
            ("Bob", 2, "10/10/25", "10/12/25", 10),
        ]
        c.executemany("INSERT INTO borrowed_books (student_name, book_id, borrow_date, return_date, fine) VALUES (?, ?, ?, ?, ?)", sample_borrowed)

    conn.commit()
    conn.close()

class LibraryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Library Management System")
        self.root.geometry("950x600")
        self.root.configure(bg="#f5f5f5")

        self.setup_ui()
        self.refresh_book_list()
        self.refresh_table()

    def setup_ui(self):

        form_frame = ttk.LabelFrame(self.root, text="Borrow Book", padding=15)
        form_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(form_frame, text="Student Name:").grid(row=0, column=0, sticky="w", pady=5)
        self.student_name = ttk.Entry(form_frame, width=30)
        self.student_name.grid(row=0, column=1, pady=5, padx=5)

        ttk.Label(form_frame, text="Select Book:").grid(row=1, column=0, sticky="w", pady=5)
        self.book_combo = ttk.Combobox(form_frame, width=28, state="readonly")
        self.book_combo.grid(row=1, column=1, pady=5, padx=5)

        today = date.today()

        ttk.Label(form_frame, text="Borrow Date:").grid(row=2, column=0, sticky="w", pady=5)
        self.borrow_date = DateEntry(form_frame, date_pattern="mm/dd/yy", width=27)
        self.borrow_date.set_date(today)
        self.borrow_date.grid(row=2, column=1, pady=5, padx=5)

        ttk.Label(form_frame, text="Return Date:").grid(row=3, column=0, sticky="w", pady=5)
        self.return_date = DateEntry(form_frame, date_pattern="mm/dd/yy", width=27)
        self.return_date.set_date(today)
        self.return_date.grid(row=3, column=1, pady=5, padx=5)

        btn_frame = tk.Frame(form_frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=10)

        self.btn_add = tk.Button(btn_frame, text="Add", bg="green", fg="white", width=10, command=self.add_record)
        self.btn_add.grid(row=0, column=0, padx=5)

        self.btn_delete = tk.Button(btn_frame, text="Delete", bg="red", fg="white", width=10, command=self.delete_record)
        self.btn_delete.grid(row=0, column=1, padx=5)

        self.btn_clear = tk.Button(btn_frame, text="Clear", bg="grey", fg="white", width=10, command=self.clear_form)
        self.btn_clear.grid(row=0, column=2, padx=5)

        search_frame = ttk.Frame(self.root, padding=10)
        search_frame.pack(fill="x")

        ttk.Label(search_frame, text="Search:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.refresh_table())
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side="left", padx=5)

        self.total_label = ttk.Label(search_frame, text="Total Records: 0")
        self.total_label.pack(side="right")

        table_frame = tk.Frame(self.root)
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("ID", "Student", "Book", "Borrow Date", "Return Date", "Fine")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center", width=120)
        self.tree.column("ID", width=50)

        style = ttk.Style()
        style.configure("Treeview.Heading", background="#007acc", foreground="white", font=('Arial', 10, 'bold'))
        style.map("Treeview", background=[("selected", "#007acc")])

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

    def refresh_book_list(self):
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT id, title FROM books WHERE quantity > 0")
        self.available_books = c.fetchall()
        self.book_combo["values"] = [b[1] for b in self.available_books]
        conn.close()

    def refresh_table(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        query = """
            SELECT borrowed_books.id, student_name, books.title, borrow_date, return_date, fine
            FROM borrowed_books
            JOIN books ON borrowed_books.book_id = books.id
        """
        c.execute(query)
        rows = c.fetchall()
        conn.close()

        search_text = self.search_var.get().lower()
        filtered = [r for r in rows if search_text in r[1].lower() or search_text in r[2].lower()]

        for row in filtered:
            tag = "late" if row[5] > 0 else ""
            self.tree.insert("", "end", values=row, tags=(tag,))
        self.tree.tag_configure("late", background="#ffcccc")
        self.total_label.config(text=f"Total Records: {len(filtered)}")

    def add_record(self):
        name = self.student_name.get().strip()
        book_title = self.book_combo.get().strip()
        borrow_date = self.borrow_date.get_date()
        return_date = self.return_date.get_date()

        if not name or not book_title:
            messagebox.showwarning("Warning", "Please enter all fields.")
            return

        if borrow_date < date.today():
            messagebox.showerror("Error", "Borrow date cannot be in the past.")
            return
        if return_date < borrow_date:
            messagebox.showerror("Error", "Return date cannot be before borrow date.")
            return

        book_id = None
        for b in self.available_books:
            if b[1] == book_title:
                book_id = b[0]

        days_late = (date.today() - return_date).days
        fine = 5 * days_late if days_late > 0 else 0

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO borrowed_books (student_name, book_id, borrow_date, return_date, fine) VALUES (?, ?, ?, ?, ?)",
                  (name, book_id, borrow_date.strftime("%m/%d/%y"), return_date.strftime("%m/%d/%y"), fine))
        c.execute("UPDATE books SET quantity = quantity - 1 WHERE id = ?", (book_id,))
        conn.commit()
        conn.close()

        self.refresh_book_list()
        self.refresh_table()
        self.clear_form()
        messagebox.showinfo("Success", "Book borrowed successfully!")

    def delete_record(self):
        selected = self.tree.focus()
        if not selected:
            messagebox.showwarning("Warning", "Select a record to delete.")
            return
        record = self.tree.item(selected, "values")
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this record?"):
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            c.execute("SELECT book_id FROM borrowed_books WHERE id = ?", (record[0],))
            book_id = c.fetchone()[0]
            c.execute("DELETE FROM borrowed_books WHERE id = ?", (record[0],))
            c.execute("UPDATE books SET quantity = quantity + 1 WHERE id = ?", (book_id,))
            conn.commit()
            conn.close()
            self.refresh_table()
            self.refresh_book_list()

    def clear_form(self):
        self.student_name.delete(0, tk.END)
        self.book_combo.set("")
        self.borrow_date.set_date(date.today())
        self.return_date.set_date(date.today())

if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    app = LibraryApp(root)
    root.mainloop()
