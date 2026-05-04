import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import numpy as np
import cv2
import os


class HSLProcessor:
    def __init__(self, root):
        self.root = root
        self.root.title("HSL Корректор - Вариант 14")

        self.original_img = None  # Исходное изображение в RGB (numpy array)
        self.original_hsl = None  # Исходное изображение в HSL (numpy array)
        self.current_img = None  # Текущее измененное изображение в RGB (numpy array)
        self.display_photo = None  # Изображение для Tkinter
        self.scale_factor = 1.0  # Масштаб для корректного маппинга координат мыши

        self.setup_ui()

    def setup_ui(self):
        # Панель кнопок
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        tk.Button(btn_frame, text="Загрузить изображение", command=self.load_image).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Сохранить", command=self.save_image).pack(side=tk.LEFT, padx=5)

        # Панель ползунков
        slider_frame = tk.Frame(self.root)
        slider_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        tk.Label(slider_frame, text="Hue (Тон) Offset").pack()
        self.h_scale = tk.Scale(slider_frame, from_=-180, to=180, orient=tk.HORIZONTAL, command=self.update_image)
        self.h_scale.pack(pady=5)

        tk.Label(slider_frame, text="Saturation (Насыщенность)").pack()
        self.s_scale = tk.Scale(slider_frame, from_=-100, to=100, orient=tk.HORIZONTAL, command=self.update_image)
        self.s_scale.pack(pady=5)

        tk.Label(slider_frame, text="Lightness (Светлота)").pack()
        self.l_scale = tk.Scale(slider_frame, from_=-100, to=100, orient=tk.HORIZONTAL, command=self.update_image)
        self.l_scale.pack(pady=5)

        # Информационная панель (Вариант 14 - Обратная связь по цвету)
        self.color_info_var = tk.StringVar()
        self.color_info_var.set("Наведите курсор на изображение")
        info_label = tk.Label(self.root, textvariable=self.color_info_var, font=("Consolas", 11), bg="#f0f0f0",
                              relief=tk.SUNKEN)
        info_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)

        # Холст для изображения
        self.canvas = tk.Canvas(self.root, width=800, height=600, bg="gray")
        self.canvas.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH)
        self.canvas.bind("<Motion>", self.on_mouse_move)

    def imread_unicode(self, path):
        # Проверяем, существует ли файл вообще, чтобы не гадать
        if not os.path.exists(path):
            print(f"Ошибка: Файл не найден по пути {path}")
            return None

        # Читаем файл как массив байтов и декодируем
        nparr = np.fromfile(path, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        return img

    def load_image(self):
        filepath = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp")])
        if not filepath:
            return

        # Чтение изображения (OpenCV читает в BGR, переводим в RGB)
        img_bgr = self.imread_unicode(filepath)
        # img_bgr = cv2.imread(filepath)
        if img_bgr is None:
            messagebox.showerror("Ошибка", "Не удалось загрузить изображение")
            return

        self.original_img = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        self.current_img = self.original_img.copy()

        # Конвертируем в HSL один раз при загрузке для оптимизации
        self.original_hsl = self.rgb_to_hsl_vectorized(self.original_img)

        # Сброс ползунков
        self.h_scale.set(0)
        self.s_scale.set(0)
        self.l_scale.set(0)

        self.render_image()

    def save_image(self):
        if self.current_img is None:
            return
        filepath = filedialog.asksaveasfilename(defaultextension=".png",
                                                filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")])
        if filepath:
            # Возвращаем в BGR для сохранения через OpenCV
            img_bgr = cv2.cvtColor(self.current_img, cv2.COLOR_RGB2BGR)
            cv2.imwrite(filepath, img_bgr)
            messagebox.showinfo("Успех", "Изображение сохранено")

    def update_image(self, event=None):
        if self.original_hsl is None:
            return

        dh = self.h_scale.get()
        ds = self.s_scale.get() / 100.0
        dl = self.l_scale.get() / 100.0

        # Копируем исходный HSL для изменений
        H, S, L = self.original_hsl[:, :, 0], self.original_hsl[:, :, 1], self.original_hsl[:, :, 2]

        # Применяем сдвиги
        H_new = (H + dh) % 360.0
        S_new = np.clip(S + ds, 0.0, 1.0)
        L_new = np.clip(L + dl, 0.0, 1.0)

        hsl_new = np.stack([H_new, S_new, L_new], axis=-1)

        # Обратное преобразование
        self.current_img = self.hsl_to_rgb_vectorized(hsl_new)
        self.render_image()

    def render_image(self):
        # Масштабирование для экрана (чтобы большие картинки влезали)
        h, w = self.current_img.shape[:2]
        canvas_w, canvas_h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if canvas_w == 1: canvas_w, canvas_h = 800, 600

        self.scale_factor = min(canvas_w / w, canvas_h / h)
        new_w, new_h = int(w * self.scale_factor), int(h * self.scale_factor)

        img_resized = cv2.resize(self.current_img, (new_w, new_h), interpolation=cv2.INTER_AREA)

        img_pil = Image.fromarray(img_resized)
        self.display_photo = ImageTk.PhotoImage(img_pil)

        self.canvas.delete("all")
        self.canvas.create_image(canvas_w // 2, canvas_h // 2, anchor=tk.CENTER, image=self.display_photo)

    def on_mouse_move(self, event):
        """Вариант 14: Обратная связь по цвету под курсором"""
        if self.original_img is None or self.current_img is None:
            return

        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()

        img_h, img_w = self.original_img.shape[:2]
        scaled_w = int(img_w * self.scale_factor)
        scaled_h = int(img_h * self.scale_factor)

        # Координаты левого верхнего угла изображения на холсте
        offset_x = (canvas_w - scaled_w) // 2
        offset_y = (canvas_h - scaled_h) // 2

        # Пересчет координат мыши в координаты исходного массива
        img_x = int((event.x - offset_x) / self.scale_factor)
        img_y = int((event.y - offset_y) / self.scale_factor)

        if 0 <= img_x < img_w and 0 <= img_y < img_h:
            r_orig, g_orig, b_orig = self.original_img[img_y, img_x]
            r_new, g_new, b_new = self.current_img[img_y, img_x]

            info_text = (f"Координаты: ({img_x}, {img_y}) | "
                         f"ИСХОДНЫЙ RGB: ({r_orig:3}, {g_orig:3}, {b_orig:3}) ➔ "
                         f"НОВЫЙ RGB: ({r_new:3}, {g_new:3}, {b_new:3})")
            self.color_info_var.set(info_text)
        else:
            self.color_info_var.set("Курсор вне изображения")

    # --- РУЧНАЯ РЕАЛИЗАЦИЯ ПРЕОБРАЗОВАНИЙ (ВЕКТОРИЗОВАННАЯ) ---
    def rgb_to_hsl_vectorized(self, img):
        img_norm = img.astype(np.float32) / 255.0
        R, G, B = img_norm[:, :, 0], img_norm[:, :, 1], img_norm[:, :, 2]

        cmax = np.max(img_norm, axis=2)
        cmin = np.min(img_norm, axis=2)
        delta = cmax - cmin

        L = (cmax + cmin) / 2.0
        H = np.zeros_like(R)
        S = np.zeros_like(R)

        mask = delta != 0

        # Избегаем деления на ноль при вычислении S
        denom = 1.0 - np.abs(2.0 * L - 1.0)
        denom_mask = denom != 0
        S_mask = mask & denom_mask
        S[S_mask] = delta[S_mask] / denom[S_mask]

        # Вычисление H
        idx_r = (cmax == R) & mask
        H[idx_r] = (60.0 * ((G[idx_r] - B[idx_r]) / delta[idx_r]) + 360.0) % 360.0

        idx_g = (cmax == G) & mask
        H[idx_g] = (60.0 * ((B[idx_g] - R[idx_g]) / delta[idx_g]) + 120.0) % 360.0

        idx_b = (cmax == B) & mask
        H[idx_b] = (60.0 * ((R[idx_b] - G[idx_b]) / delta[idx_b]) + 240.0) % 360.0

        return np.stack([H, S, L], axis=-1)

    def hsl_to_rgb_vectorized(self, hsl):
        H, S, L = hsl[:, :, 0], hsl[:, :, 1], hsl[:, :, 2]

        C = (1.0 - np.abs(2.0 * L - 1.0)) * S
        X = C * (1.0 - np.abs((H / 60.0) % 2.0 - 1.0))
        m = L - C / 2.0

        R, G, B = np.zeros_like(H), np.zeros_like(H), np.zeros_like(H)
        H_prime = H / 60.0

        # Распределение по секторам цветового круга
        c0 = (H_prime >= 0) & (H_prime < 1)
        c1 = (H_prime >= 1) & (H_prime < 2)
        c2 = (H_prime >= 2) & (H_prime < 3)
        c3 = (H_prime >= 3) & (H_prime < 4)
        c4 = (H_prime >= 4) & (H_prime < 5)
        c5 = (H_prime >= 5) & (H_prime < 6)

        R[c0], G[c0], B[c0] = C[c0], X[c0], 0
        R[c1], G[c1], B[c1] = X[c1], C[c1], 0
        R[c2], G[c2], B[c2] = 0, C[c2], X[c2]
        R[c3], G[c3], B[c3] = 0, X[c3], C[c3]
        R[c4], G[c4], B[c4] = X[c4], 0, C[c4]
        R[c5], G[c5], B[c5] = C[c5], 0, X[c5]

        rgb = np.stack([R + m, G + m, B + m], axis=-1)
        return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1024x768")
    app = HSLProcessor(root)
    root.mainloop()