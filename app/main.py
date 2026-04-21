import socket  # noqa: F401
import threading


def parse_resp(data):
    lines = data.split(b"\r\n")
    if lines[0].startswith(b"*"):
        # RESP Array
        
        num_elements = int(lines[0][1:])
        elements = []
        idx = 1
        for _ in range(num_elements):
            if idx >= len(lines):
                break
            if lines[idx].startswith(b"$"):
                length = int(lines[idx][1:])
                if length == -1:
                    elements.append(None)
                    idx += 2
                else:
                    elements.append(lines[idx + 1])
                    idx += 2
            else:
                elements.append(lines[idx])
                idx += 1
        return elements
    return []


def handle_client(connection):
    SETS = {}
    while True:
        data = connection.recv(1024)
        if not data:
            break
        command_parts = parse_resp(data)
        if not command_parts:
            continue
        command = command_parts[0].upper() if command_parts[0] else ""
        if command == b"PING":
            connection.sendall(b"+PONG\r\n")
        elif command == b"ECHO" and len(command_parts) > 1:
            message = command_parts[1]
            response = f"${len(message)}\r\n{message.decode()}\r\n".encode()
            connection.sendall(response)
        elif command == b"SET" and len(command_parts) == 3:
            print(command_parts[0])
            print(command_parts[1])
            print(command_parts[1][2::-1])
            print(command_parts[2])
            connection.sendall(b"+OK\r\n")

    connection.close()


def main():
    server_socket = socket.create_server(("localhost", 6379), reuse_port=True)

    while True:
        connection, _ = server_socket.accept()
        
        thread = threading.Thread(target=handle_client, args=(connection,))
        thread.start()


if __name__ == "__main__":
    main()
