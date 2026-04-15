import socket  # noqa: F401


def main():
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!")

    # Uncomment the code below to pass the first stage
    #
    connection, _ = socket.create_server(("localhost", 6379), reuse_port=True)
    connection.sendall(b"+PONG\r\n") # wait for client


if __name__ == "__main__":
    main()
