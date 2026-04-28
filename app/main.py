import socket  # noqa: F401
import threading
import time

#The messiest and 100% broken code. Well at least i am doing it 🫠

sets = {}
lists = {}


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


def handledeletekey(sleeptime, type, key):
    sleeptime = int(sleeptime.decode())
    if type == "PX":
        time.sleep(sleeptime / 1000)
        try:
            del sets[key]
        except:
            print("Key does not exist already")
    else:
        time.sleep(sleeptime)
    try:
        del sets[key]
    except:
        print("Key does not exist already")

def lpop(command_parts, connection):
    listname = command_parts[1]
    if listname not in lists or lists[listname] == []:
        connection.sendall(b"$-1\r\n")
    elif len(command_parts) == 3:
        pops = int(command_parts[2].decode())
        removed_item = lists[listname][0:pops]
        lists[listname] = lists[listname][pops:]
        response = f"*{len(removed_item)}\r\n"
        for item in removed_item:
            response += f"${len(item.decode())}\r\n{item.decode()}\r\n"
        connection.sendall(response.encode())
    else:
        removed_item = lists[listname].pop(0)
        connection.sendall(f"${len(removed_item.decode())}\r\n{removed_item.decode()}\r\n".encode())


blpoporder = []

def blpop(command_parts, connection):   
    blpoporder.append(connection)
    listname = command_parts[1]
    sleeptime = float(command_parts[2].decode())    
    if sleeptime != 0:
        time.sleep(sleeptime)
        try:
            if lists[listname] == None:
                connection.sendall(b"*-1\r\n")       
                return 0
        except KeyError:
            connection.sendall(b"*-1\r\n")
            return 0
    elif sleeptime == 0:
        while True:
            try:
                if lists[listname] != None and blpoporder[0] == connection:
                    break
            except Exception:
                pass
    removed_item = lists[listname].pop(0)
    blpoporder.pop(0)
    connection.sendall(f"*2\r\n${len(listname.decode())}\r\n{listname.decode()}\r\n${len(removed_item.decode())}\r\n{removed_item.decode()}\r\n".encode())
    
redis_stream = {}

def xadd(command_parts, connection):
    temp = command_parts[2].decode()
    newmillisecondstime, newsequencenumber = temp.split("-")
    newmillisecondstime, newsequencenumber = int(newmillisecondstime), int(newsequencenumber)
    try:
        for key in redis_stream[command_parts[1]][0].keys():
            key = key.decode()
            oldmillisecondstime, oldsequencenumber = key.split("-")
            oldmillisecondstime, oldsequencenumber = int(oldmillisecondstime), int(oldsequencenumber)
        if newmillisecondstime == 0 and newsequencenumber == 0:
            connection.sendall(b"-ERR The ID specified in XADD must be greater than 0-0\r\n")
            return "0-0 is not accepted"   
        if newmillisecondstime < oldmillisecondstime:
            connection.sendall(b"-ERR The ID specified in XADD is equal or smaller than the target stream top item\r\n")
            return "New time is smaller than the old one"
        if newmillisecondstime == oldmillisecondstime and newsequencenumber <= oldsequencenumber:
            connection.sendall(b"-ERR The ID specified in XADD is equal or smaller than the target stream top item\r\n")
            return "if newmilliseconds and old are equal then the newseq must be greater than the old one"  
    except:
        pass              
    try:
        if redis_stream[command_parts[1]][0] == None:
            if newmillisecondstime >= 0 and newsequencenumber >= 0:
 
                redis_stream[command_parts[1]] = [{command_parts[2]: {}}]
                for index in range(3, len(command_parts), 2):
                    redis_stream[command_parts[1]][0][command_parts[2]][command_parts[index]] = command_parts[index+1]
                connection.sendall(f"${len(command_parts[2].decode())}\r\n{command_parts[2].decode()}\r\n".encode())
    except:
        pass


def handle_client(connection):
    while True:
        data = connection.recv(1024)
        if not data:
            break
        command_parts = parse_resp(data)
        if not command_parts:
            continue
        command = command_parts[0].upper() if command_parts[0] else ""


        if command == b"XADD":
            xadd(command_parts, connection)


        elif command == b"TYPE":
            if command_parts[1] in redis_stream:
                connection.sendall(b"+stream\r\n")
            if command_parts[1] in sets:
                connection.sendall(b"+string\r\n")
            else:
                connection.sendall(b"+none\r\n")
            
        #LISTS COMMAND AND THE EASY ONES.
        elif command == b"PING":
            connection.sendall(b"+PONG\r\n")

        elif command == b"ECHO" and len(command_parts) > 1:
            message = command_parts[1]
            response = f"${len(message)}\r\n{message.decode()}\r\n".encode()
            connection.sendall(response)

        elif command == b"SET":
            if len(command_parts) == 3:
                sets[command_parts[1]] = command_parts[2]
                connection.sendall(b"+OK\r\n")
            elif len(command_parts) == 5 and (command_parts[3].upper().decode() == "PX" or command_parts[3].upper().decode() == "EX"):
                sets[command_parts[1]] = command_parts[2]
                DeleteThread = threading.Thread(
                    target=handledeletekey,
                    args=(command_parts[4], command_parts[3].upper().decode(), command_parts[1]),
                    daemon=True,
                )
                DeleteThread.start()
                connection.sendall(b"+OK\r\n")          

        elif command == b"GET" and len(command_parts) == 2:
            if command_parts[1] not in sets:
                connection.sendall(b"$-1\r\n")
            elif command_parts[1] in sets:
                message = sets[command_parts[1]]
                response = f"${len(message)}\r\n{message.decode()}\r\n".encode()
                connection.sendall(response)

        elif command == b"RPUSH":
            listname = command_parts[1]
            if listname not in lists:
                lists[listname] = []            
            append_elements = command_parts[2:]
            print(append_elements)
            lists[listname].extend(append_elements)
            response = f":{len(lists[listname])}\r\n".encode() 
            connection.sendall(response)

        elif command == b"LRANGE":
            listname = command_parts[1]
            if listname not in lists:
                connection.sendall(b"*0\r\n")
            startindex = int(command_parts[2].decode())
            stopindex = int(command_parts[3].decode())
            if startindex >= len(lists[listname]) or (startindex > stopindex and stopindex > 0):
                connection.sendall(b"*0\r\n")
            elif startindex < 0 or stopindex < 0:
                response = f"*{len(lists[listname][startindex:None if stopindex == -1 or abs(stopindex) > len(lists[listname]) else stopindex + 1])}\r\n"
                for item in lists[listname][startindex:None if stopindex == -1 or abs(stopindex) > len(lists[listname]) else stopindex + 1]:             
                    item = item.decode()
                    response += f"${len(item)}\r\n{item}\r\n"
                response = response.encode()
                connection.sendall(response)
            else:
                response = f"*{len(lists[listname][startindex:None if stopindex >= len(lists[listname]) else stopindex + 1])}\r\n"
                for item in lists[listname][startindex:None if stopindex >= len(lists[listname]) else stopindex + 1]:                
                    item = item.decode()
                    response += f"${len(item)}\r\n{item}\r\n"
                response = response.encode()
                connection.sendall(response)

        elif command == b"LPUSH":
            listname = command_parts[1]
            if listname not in lists:
                lists[listname] = []            
            append_elements = command_parts[2:]
            for element in append_elements:
                lists[listname].insert(0, element)
            response = f":{len(lists[listname])}\r\n".encode() 
            connection.sendall(response)

        elif command == b"LLEN":
            listname = command_parts[1]
            if listname not in lists:
                connection.sendall(b":0\r\n") 
            else:
                connection.sendall(f":{len(lists[listname])}\r\n".encode())

        elif command == b"LPOP":
            lpop(command_parts, connection)
            
        elif command == b"BLPOP":
            time.sleep(0.1)
            threading.Thread(
                    target=blpop,
                    args=(command_parts, connection),
                    daemon=True,
                ).start()
            


    connection.close()


def main():
    server_socket = socket.create_server(("localhost", 6379), reuse_port=True)
    while True:
        connection, _ = server_socket.accept()
        thread = threading.Thread(target=handle_client, args=(connection,))
        thread.start()


if __name__ == "__main__":
    main()
