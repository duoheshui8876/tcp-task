import socket
import threading
from reverse_utils import unpack_header, pack_packet, write_log

# 规定日志文件名
LOG_FILE = "run_log.txt"


def handle_one_client(client_socket, client_address):

    #这个函数专门负责连进来的某一个客户端。因为用了多线程，所以每个客户端都会单独跑在这个函数里。

    print(f"[+] 连进来一个客户端，IP和端口是: {client_address}")

    try:
        # ---------------- 阶段 1：接收并处理初始化报文 ----------------
        #先收 6 个字节的头部（2字节Type + 4字节N）
        header = client_socket.recv(6)
        if not header or len(header) < 6:
            return

        # 拆包，拿到里面的报文类型和总块数 N
        p_type, N = unpack_header(header)

        # 写入接收日志
        write_log(LOG_FILE, "RECEIVE", p_type, N, f"收到来自 {client_address} 的初始化请求")
        print(f"[*] 客户端告诉我，它接下来一共要发 {N} 个数据块过来。")

        # 检查类型是不是 1
        if p_type == 1:
            # 回复一个 agree 报文
            agree_packet = pack_packet(2, 0)
            client_socket.sendall(agree_packet)

            # 写入发送日志
            write_log(LOG_FILE, "SEND", 2, 0, f"回复 {client_address} 同意报文 agree")
            print("[*] 我已经回复 agree 报文，允许客户端开始发货。")
        else:
            print("[-] 报文类型不对，不是初始化报文，断开连接！")
            return

        # ---------------- 阶段 2：用一个 for 循环，收发 N 次数据 ----------------
        for i in range(N):
            # 1. 先收第 i 块的 6 字节头部
            req_header = client_socket.recv(6)
            if not req_header or len(req_header) < 6:
                break

            req_type, length = unpack_header(req_header)

            # 2. 根据头部里的 length，收后续的真正文本数据
            chunk_data = b""
            while len(chunk_data) < length:
                packet = client_socket.recv(length - len(chunk_data))
                if not packet:
                    break
                chunk_data += packet

            write_log(LOG_FILE, "RECEIVE", req_type, length, f"收到第 {i + 1}/{N} 块原始数据")

            # 3. 把收到的 ASCII 字节解码成字符串并反转
            text_str = chunk_data.decode('ascii', errors='ignore')
            reversed_str = text_str[::-1]
            reversed_bytes = reversed_str.encode('ascii')

            # 4. 封装成反转响应报文并发送
            ans_packet = pack_packet(4, len(reversed_bytes), reversed_bytes)
            client_socket.sendall(ans_packet)

            write_log(LOG_FILE, "SEND", 4, len(reversed_bytes), f"回复第 {i + 1}/{N} 块反转数据")
            print(f"[+] 成功处理第 {i + 1}/{N} 块: [{text_str}] -> [{reversed_str}]")

        print(f"[+] 与客户端 {client_address} 的任务圆满完成！\n")

    except Exception as e:
        print(f"[-] 处理客户端 {client_address} 时发生错误: {e}")
    finally:
        client_socket.close()


def main():
    # 创建主 Socket
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # 允许端口复用，防止反复重启Server时报错端口被占用
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    # 绑定 IP 和端口，0.0.0.0 代表监听所有网卡，端口 12345
    server_socket.bind(('0.0.0.0', 12345))

    # 开始监听
    server_socket.listen(5)
    print("[*] 服务器成功启动！正在死循环等待客户端连入...")

    # 用一个死循环，永远在等待新客户端连进来
    while True:
        # 当有客户端连进来时，accept() 会解冻并返回一个新 socket
        client_socket, client_address = server_socket.accept()

        # 创建一个多线程，把新 socket 传过去
        new_thread = threading.Thread(target=handle_one_client, args=(client_socket, client_address))

        # 启动线程
        new_thread.start()

if __name__ == "__main__":
    main()