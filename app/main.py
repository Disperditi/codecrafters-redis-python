import socket  # noqa: F401
import threading
import time


memDict = {}


def handleKeyDelete(expiration_time, expiration_type, key):
    global memDict
    # current_time = time.time()
    if "PX" == expiration_type:
        time.sleep(expiration_time / 1000)
    else:
        time.sleep(expiration_time)
    try:
        del memDict[key]
    except:
        print("Key does not exist already")
    return


def handleClient(connec, addr):
    print(f"Connected with {addr}")
    global memDict
    # GET command and SET COMMAND
    # Assuming only getting the   SET foo bar -- *3\r\n$3\r\nSET\$3\r\nfoo\r\n$3\r\nbar\r\n
    # data milega bytes stream
    # data decode -> string
    # *2\r\n$3\r\nGET\r\n$3\r\nfoo\r\n
    # ['*3','3',SET,$3,foo,$3,bar,$2, PX,, $4,1000]
    # 0,     1,   2 ,3 ,4, 5 ,6,   7,  8 ,9,10

    try:
        while True:
            data = connec.recv(1024)
            if not data:
                break
            resp = b"-ERR unknown command\r\n"
            decodedData = data.decode()
            parsedArray = decodedData.split("\r\n")
            cmd = parsedArray[2].strip().upper()

            if "SET" == cmd:
                parsedArray = decodedData.split("\r\n")

                key = parsedArray[4].strip()
                print(key)

                value = parsedArray[6].strip()

                # assuming px or ex present
                if len(parsedArray) >= 11:
                    command_expiry = parsedArray[8].strip().upper()

                    if "PX" == command_expiry or "EX" == command_expiry:
                        expiration_time = int(parsedArray[10].strip())
                        if "EX" == command_expiry:
                            print("")
                            expiration_type = "EX"
                            deletionThread = threading.Thread(
                                target=handleKeyDelete,
                                args=(expiration_time, expiration_type, key),
                                daemon=True,
                            )
                            # delete the key pair
                            deletionThread.start()

                        elif "PX" == command_expiry:
                            print("")
                            expiration_type = "PX"

                            deletionThread = threading.Thread(
                                target=handleKeyDelete,
                                args=(expiration_time, expiration_type, key),
                                daemon=True,
                            )
                            deletionThread.start()

                            # delete after the miliseconds
                print(value)
                memDict[key] = value
                resp = b"+OK\r\n"

            elif "GET" == cmd:
                key = parsedArray[4].strip()
                if key not in memDict:
                    resp = b"$-1\r\n"
                else:
                    value = memDict[key]
                    resp = (
                        b"$"
                        + str(len(value)).encode()
                        + b"\r\n"
                        + str(value).encode()
                        + b"\r\n"
                    )

            elif "PING" == cmd:
                resp = b"+PONG\r\n"
            elif "ECHO" == cmd:
                string_to_be_returned = parsedArray[4].strip()
                print(string_to_be_returned)
                response = string_to_be_returned.encode("utf-8")

                resp = b"$" + str(len(response)).encode() + b"\r\n" + response + b"\r\n"

            print(resp)
            connec.sendall(resp)
    finally:
        connec.close()
        print(f"Connnection is closed")


def main():
    print("Logs from your program will appear here!")

    server_socket = socket.create_server(("localhost", 6379), reuse_port=True)

    while True:
        connec, addr = server_socket.accept()
        thread = threading.Thread(target=handleClient, args=(connec, addr), daemon=True)
        thread.start()


# use try except for more error handling

if __name__ == "__main__":
    main()