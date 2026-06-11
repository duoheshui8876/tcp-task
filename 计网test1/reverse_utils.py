import random
import struct
from datetime import datetime


def calculate_chunks(file_size, l_min, l_max, chunk_seed):
    # 根据文件总大小和 [Lmin, Lmax] 范围，算出总块数 N 和每块的长度

    # 必须固定随机数种子，确保每次运行切出来的块一模一样
    random.seed(chunk_seed)

    chunk_sizes = []
    remaining_bytes = file_size

    while remaining_bytes > 0:
        # 情况1：如果剩下的字节数已经小于或等于 l_min 了，剩下的直接整体算作最后一块
        if remaining_bytes <= l_min:
            chunk_sizes.append(remaining_bytes)
            break

        # 正常情况下，在 [l_min, l_max] 之间随机猜一个长度
        current_chunk = random.randint(l_min, l_max)

        # 情况2：如果随机出来的长度比剩下的总长度还大，直接把剩下的当成最后一块
        if current_chunk >= remaining_bytes:
            chunk_sizes.append(remaining_bytes)
            break

        # 情况3：如果减去这块后，剩下的字节数小于 l_min
        # 为了保证最后一块合法，我们不能把剩下的切得太小
        # 所以这时候不切了，把剩下的整体打包作为最后一块
        if remaining_bytes - current_chunk < l_min:
            chunk_sizes.append(remaining_bytes)
            break

        # 满足所有条件，正常切下一块
        chunk_sizes.append(current_chunk)
        remaining_bytes -= current_chunk

    # 返回一个元组：总块数N, 存了每块长度的列表
    return len(chunk_sizes), chunk_sizes


def pack_packet(packet_type, length_or_n, data=b""):

    #根据作业图2的报文格式进行二进制打包 Type: 2 字节 Length/N: 4 字节 Data: 后续跟着的文本字节
    # '!HI' 的含义：! 代表网络字节序(大端), H 代表2字节整数, I 代表4字节整数
    header = struct.pack('!HI', packet_type, length_or_n)
    return header + data


def unpack_header(header_bytes):

    #收到报文时，把前 6 个字节的头部拆解出来
    packet_type, length_or_n = struct.unpack('!HI', header_bytes)
    return packet_type, length_or_n


def write_log(filename, event_type, packet_type, length_or_n, msg=""):

    #自动生成 run_log.txt 日志的函数 event_type: "SEND" 或 "RECEIVE"

    # 获取系统当前时间，格式化成 年-月-日 时:分:秒.毫秒
    now_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]

    # 拼成一行整齐的日志
    log_line = f"[{now_time}] [{event_type}] Type:{packet_type}, N/Length:{length_or_n} | {msg}\n"

    # 用 'a' 追加模式写入文件，不存在会自动创建
    with open(filename, 'a', encoding='utf-8') as f:
        f.write(log_line)
