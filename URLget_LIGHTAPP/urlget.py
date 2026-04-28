import random
import requests
import urllib
from lxml import html
import csv
import urllib.parse
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import threading
from datetime import datetime


class RedmineAttachmentExtractor:
    def __init__(self, root):
        self.root = root
        titles = [
            "URL连接获取工具",
            "对的这就是URL连接获取工具",
            "哦..URL连接获取工具",
            "什么是URL连接获取工具",
            "问题管理平台URL连接获取工具",
            "自制的URL连接获取工具",
            "一个URL连接获取工具",
            "这是URL连接获取工具",
            "URL连接获取工具",
            "URL连接获取工具",
            "URL连接获取工具",
            "你有没有发现这里每次都不同",
            "U！R！L！",
            "听我说，你点一下那个找csv文件就可以用了",
            "URL获取工具...点杯奶茶吗",
            "URL获取工具，我优化小工具，小工具优化我",
            "URL获取工具，这个小工具有自动销毁功能...骗你的",
            "URL获取工具，你要不要试试自己写一个？很有意思的",
            "有时候我会想..有时候我会想...有时候我会想",
            "URL获取工具.. 我不知道会不会报错"
        ]
        random_tilte = random.choice(titles)
        self.root.title(random_tilte)
        self.root.geometry("800x600")
        self.root.resizable(True, True)

        # 设置样式
        style = ttk.Style()
        style.theme_use('clam')

        # 创建主框架
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置网格权重
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)

        # 文件选择区域
        ttk.Label(main_frame, text="选择CSV文件:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.file_path_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.file_path_var, width=50).grid(row=0, column=1, sticky=(tk.W, tk.E),
                                                                              padx=5, pady=5)
        ttk.Button(main_frame, text="浏览...", command=self.select_file).grid(row=0, column=2, padx=5, pady=5)

        # Redmine地址配置
        ttk.Label(main_frame, text="Redmine地址:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.redmine_url_var = tk.StringVar(value="http://192.168.140.108")
        ttk.Entry(main_frame, textvariable=self.redmine_url_var, width=50).grid(row=1, column=1, sticky=(tk.W, tk.E),
                                                                                padx=5, pady=5)

        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)

        # 状态显示
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(main_frame, textvariable=self.status_var).grid(row=3, column=0, columnspan=3, sticky=tk.W, pady=5)

        # 日志显示区域
        ttk.Label(main_frame, text="运行日志:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.log_text = scrolledtext.ScrolledText(main_frame, width=80, height=20, wrap=tk.WORD)
        self.log_text.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)

        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=3, pady=10)

        self.start_button = ttk.Button(button_frame, text="开始提取", command=self.start_extraction, width=15)
        self.start_button.pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="清空日志", command=self.clear_log, width=15).pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="退出", command=self.root.quit, width=15).pack(side=tk.LEFT, padx=5)

        # 初始化变量
        self.is_running = False
        self.extracted_count = 0
        self.total_count = 0
        self.output_file = None  # 存储输出文件路径
        self.csv_writer = None  # 存储CSV写入器
        self.csv_file = None  # 存储文件句柄

        # 配置日志标签颜色
        self.log_text.tag_config("error", foreground="red")
        self.log_text.tag_config("success", foreground="green")
        self.log_text.tag_config("info", foreground="blue")
        self.log_text.tag_config("warning", foreground="orange")

    def log(self, message, tag=None):
        """添加日志信息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"

        self.log_text.insert(tk.END, log_message, tag)
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    def select_file(self):
        """选择CSV文件"""
        filename = filedialog.askopenfilename(
            title="选择CSV文件",
            filetypes=[("CSV文件", "*.csv"), ("所有文件", "*.*")]
        )
        if filename:
            self.file_path_var.set(filename)
            self.log(f"已选择文件: {filename}", "info")

    def clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)

    def askURL(self, url):
        """获取网页内容"""
        head = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.122 Safari/537.36"
        }
        request = urllib.request.Request(url, headers=head)

        try:
            response = urllib.request.urlopen(request, timeout=10)
            html_content = response.read().decode("utf-8")
            return html_content
        except urllib.error.URLError as e:
            if hasattr(e, "code"):
                self.log(f"HTTP错误 {e.code}: {url}", "error")
            if hasattr(e, "reason"):
                self.log(f"网络错误 {e.reason}: {url}", "error")
            return ""
        except Exception as e:
            self.log(f"请求异常: {str(e)}", "error")
            return ""

    def process_issue(self, issue_id, base_url):
        """处理单个问题"""
        url = f"{base_url}/redmine/issues/{issue_id}"
        self.log(f"正在处理问题 {issue_id}...", "info")

        html_content = self.askURL(url)
        if not html_content:
            return {'issue': issue_id, 'href': 'error'}

        try:
            tree = html.fromstring(html_content)

            # 排除带有download的链接，并且只提取附件链接
            href_xpath = '//div[@class="attachments"]//table//a[contains(@href, "/redmine/attachments/") and not(contains(@class, "download"))]/@href'
            hrefs = tree.xpath(href_xpath)

            if hrefs:
                decoded_urls = []
                for href in hrefs:
                    try:
                        decoded_href = urllib.parse.unquote(href, encoding='utf-8')
                        full_url = base_url + decoded_href
                        decoded_urls.append(full_url)
                        self.log(f"  发现附件: {decoded_href}", "success")
                    except Exception as decode_error:
                        self.log(f"  解码出错: {decode_error}", "warning")
                        full_url = base_url + href
                        decoded_urls.append(full_url)

                unique_urls = list(set(decoded_urls))
                self.log(f"  问题 {issue_id} 找到 {len(unique_urls)} 个附件", "success")
                return {'issue': issue_id, 'href': '\n'.join(unique_urls)}
            else:
                self.log(f"  问题 {issue_id} 没有附件", "info")
                return {'issue': issue_id, 'href': 'null'}

        except Exception as e:
            self.log(f"  解析HTML时出错: {e}", "error")
            return {'issue': issue_id, 'href': 'error'}

    def init_output_file(self, original_file_path):
        """初始化输出文件"""
        file_dir = os.path.dirname(original_file_path)
        file_name = os.path.basename(original_file_path)
        file_name_without_ext = os.path.splitext(file_name)[0]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_file = os.path.join(file_dir, f"{file_name_without_ext}_attachments_{timestamp}.csv")

        # 打开文件并写入表头
        self.csv_file = open(self.output_file, 'w', encoding='utf-8-sig', newline='')
        self.csv_writer = csv.DictWriter(self.csv_file, fieldnames=['issue', 'href'])
        self.csv_writer.writeheader()
        self.csv_file.flush()  # 确保表头立即写入

        self.log(f"创建输出文件: {self.output_file}", "success")
        return self.output_file

    def write_result(self, result):
        """写入单个结果到文件"""
        if self.csv_writer:
            self.csv_writer.writerow(result)
            self.csv_file.flush()  # 立即写入磁盘

    def close_output_file(self):
        """关闭输出文件"""
        if self.csv_file:
            self.csv_file.close()
            self.csv_file = None
            self.csv_writer = None

    def start_extraction(self):
        """开始提取"""
        if self.is_running:
            messagebox.showwarning("提示", "程序正在运行中，请等待...")
            return

        csv_file = self.file_path_var.get()
        if not csv_file:
            messagebox.showerror("错误", "请先选择CSV文件！")
            return

        if not os.path.exists(csv_file):
            messagebox.showerror("错误", "文件不存在！")
            return

        base_url = self.redmine_url_var.get().rstrip('/')

        # 在新线程中执行提取任务
        thread = threading.Thread(target=self.extraction_task, args=(csv_file, base_url))
        thread.daemon = True
        thread.start()

    def extraction_task(self, csv_file, base_url):
        """提取任务（在后台线程执行）"""
        self.is_running = True
        self.start_button.config(state=tk.DISABLED)
        self.log("=" * 50, "info")
        self.log("开始提取附件链接...", "info")

        try:
            # 初始化输出文件
            self.init_output_file(csv_file)

            # 读取CSV文件
            encodings = ['gbk', 'utf-8', 'gb2312', 'gb18030']
            data = None

            for encoding in encodings:
                try:
                    with open(csv_file, 'r', encoding=encoding) as file:
                        data = list(csv.reader(file))
                    self.log(f"成功使用 {encoding} 编码读取文件", "success")
                    break
                except UnicodeDecodeError:
                    continue
                except Exception as e:
                    self.log(f"读取文件出错: {e}", "error")
                    return

            if data is None:
                self.log("无法读取CSV文件，请检查文件编码", "error")
                return

            # 提取问题ID（假设第一列是问题ID）
            issue_ids = [row[0].strip() for row in data if row and row[0].strip()]
            self.total_count = len(issue_ids)
            self.log(f"共发现 {self.total_count} 个问题ID", "info")

            self.extracted_count = 0

            for issue_id in issue_ids:
                if not self.is_running:  # 检查是否被中断
                    break

                result = self.process_issue(issue_id, base_url)

                # 立即写入结果
                self.write_result(result)

                self.extracted_count += 1
                progress = (self.extracted_count / self.total_count) * 100
                self.progress_var.set(progress)
                self.status_var.set(f"正在处理: {self.extracted_count}/{self.total_count}")

                # 每处理10个问题记录一次进度日志
                if self.extracted_count % 10 == 0:
                    self.log(f"---进度: {self.extracted_count}/{self.total_count}，结果已保存到文件---", "info")

            self.log("=" * 50, "success")
            self.log(f"处理完成！共处理 {self.extracted_count} 个问题", "success")
            self.log(f"所有结果已保存到: {self.output_file}", "success")

            # 提示用户完成
            self.root.after(0,
                            lambda: messagebox.showinfo("完成",
                                                        f"附件链接提取完成！\n结果已保存到：\n{self.output_file}"))

        except Exception as e:
            self.log(f"处理过程中出现错误: {str(e)}", "error")
            self.root.after(0, lambda: messagebox.showerror("错误", f"处理失败：{str(e)}"))

        finally:
            # 关闭输出文件
            self.close_output_file()
            self.is_running = False
            self.start_button.config(state=tk.NORMAL)
            self.status_var.set("就绪")


def main():
    """主函数"""
    root = tk.Tk()
    app = RedmineAttachmentExtractor(root)

    # 设置窗口图标（如果有的话）
    try:
        root.iconbitmap(default='icon.ico')
    except:
        pass

    # 运行主循环
    root.mainloop()


if __name__ == "__main__":
    main()