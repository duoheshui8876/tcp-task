import socket
import os
from reverse_utils import calculate_chunks, pack_packet, unpack_header, write_log

# 规定日志文件名
LOG_FILE = "run_log.txt"


def main():
    # ==================== 步骤 1：定义基本参数 ====================
    # 目标服务器的 IP 和端口，因为在同一台电脑调试，就用 127.0.0.1
    server_ip = "127.0.0.1"
    server_port = 12345

    # 这里的参数完全对应作业截图 5 里的标准例子
    l_min = 50
    l_max = 100
    chunk_seed = 42

    input_filename = r"E:\计网test1\test_file.txt"
    output_filename = r"E:\计网test1\reversed_file.txt"

    # 检查测试文件是否存在
    if not os.path.exists(input_filename):
        print(f"[-] 错误：找不到测试文件 {input_filename}")
        print("[*] 请确保左侧项目栏里的文件名叫 test_file.txt.txt，而不是 test_file.txt 或 txt！")
        return

    # ==================== 步骤 2：读取文件并计算分块 ====================
    with open(input_filename, "rb") as f:
        file_data = f.read()

    file_size = len(file_data)
    print(f"[*] 读取文件成功，总大小: {file_size} 字节")

    # 调用 utils 里的分块算法，算出总块数 N 和每块的长度
    N, chunk_sizes = calculate_chunks(file_size, l_min, l_max, chunk_seed)
    print(f"[*] 成功计算分块：总共需要分成 {N} 块")
    print(f"[*] 每块的长度分别是: {chunk_sizes}")

    # ==================== 步骤 3：建立 TCP 连接 ====================
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client_socket.connect((server_ip, server_port))
        print(f"[+] 成功连接到服务器 {server_ip}:{server_port}")
    except Exception as e:
        print(f"[-] 连接服务器失败: {e}")
        return

    try:
        # ==================== 步骤 4：发送 Initialization 报文====================
        # 构造初始化报文：Type=1, 后4字节填总块数 N
        init_packet = pack_packet(1, N)
        client_socket.sendall(init_packet)
        write_log(LOG_FILE, "SEND", 1, N, "发送初始化报文")
        print("[*] 已发送 Initialization 报文，等待服务器同意...")

        # 接收服务器的 agree 报文，固定 6 字节
        agree_header = client_socket.recv(6)
        if not agree_header or len(agree_header) < 6:
            print("[-] 接收服务器同意报文超时或失败！")
            return

        p_type, _ = unpack_header(agree_header)
        write_log(LOG_FILE, "RECEIVE", p_type, 0, "收到服务器回复的 agree")

        if p_type == 2:
            print("[+] 服务器已同意 (agree)，开始发送数据块！\n")
        else:
            print(f"[-] 服务器返回了错误的类型: {p_type}")
            return

        # ==================== 步骤 5：循环发送数据块与接收反转结果 ====================
        current_index = 0  # 记录当前切片读到文件的哪个字节位置了
        final_reversed_data = b""  # 用来拼接最终所有的反转数据

        print("--- 开始接收反转文本 ---")
        for i in range(N):
            this_chunk_size = chunk_sizes[i]
            # 从文件数据中精准切出这一块的二进制内容
            chunk_data = file_data[current_index: current_index + this_chunk_size]
            current_index += this_chunk_size

            # 构造 reverseRequest 报文 (Type=3, 后4字节是当前块长度, 后面跟数据)
            req_packet = pack_packet(3, this_chunk_size, chunk_data)
            client_socket.sendall(req_packet)
            write_log(LOG_FILE, "SEND", 3, this_chunk_size, f"发送第 {i + 1}/{N} 块数据")

            # 接收服务器的 reverseAnswer 报文
            # 1. 先收 6 字节头部
            ans_header = client_socket.recv(6)
            ans_type, ans_len = unpack_header(ans_header)

            # 2. 根据头部里的 ans_len 循环收取真正的翻转后的文本数据
            ans_data = b""
            while len(ans_data) < ans_len:
                packet = client_socket.recv(ans_len - len(ans_data))
                if not packet:
                    break
                ans_data += packet

            write_log(LOG_FILE, "RECEIVE", ans_type, ans_len, f"收到第 {i + 1}/{N} 块的反转数据")

            #在终端打印出来：“第 x 块：反转的文本”
            print(f"{i + 1}: {ans_data.decode('ascii', errors='ignore')}")

            # 把收到的每一块反转结果顺次拼起来
            final_reversed_data += ans_data

        # ==================== 步骤 6：保存最终反转文件 ====================
        with open(output_filename, "wb") as f:
            f.write(final_reversed_data)
        print(f"\n[+] 所有数据传输完毕！最终反转文件已保存至 {output_filename}")

    except Exception as e:
        print(f"[-] 运行过程中发生错误: {e}")
    finally:
        client_socket.close()
        print("[*] Socket 连接已关闭。")


if __name__ == "__main__":
    main()