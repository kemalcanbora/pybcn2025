import bluetooth

SERVICE_UUID = bluetooth.UUID("11111111-1111-1111-1111-111111111111")
TX_UUID = bluetooth.UUID("22222222-2222-2222-2222-222222222222")
RX_UUID = bluetooth.UUID("33333333-3333-3333-3333-333333333333")

DEVICE_NAME = "ESP32-DUAL"

ble = bluetooth.BLE()
ble.active(True)

# TX characteristic: notify
tx_char = (TX_UUID, bluetooth.FLAG_READ | bluetooth.FLAG_NOTIFY)

# RX characteristic: write
rx_char = (RX_UUID, bluetooth.FLAG_WRITE)
service = (SERVICE_UUID, (tx_char, rx_char))
services = (service,)

((tx_handle, rx_handle), ) = ble.gatts_register_services(services)

connections = set()

# IRQ Event constants
_IRQ_CENTRAL_CONNECT = 1
_IRQ_CENTRAL_DISCONNECT = 2
_IRQ_GATTS_WRITE = 3

def irq(event, data):
    global connections

    if event == _IRQ_CENTRAL_CONNECT:
        conn_handle, _, _ = data
        connections.add(conn_handle)
        print("Client connected:", conn_handle)

    elif event == _IRQ_CENTRAL_DISCONNECT:
        conn_handle, _, _ = data
        connections.discard(conn_handle)
        print("Client disconnected:", conn_handle)
        ble.gap_advertise(100_000, adv_data)

    elif event == _IRQ_GATTS_WRITE:
        conn_handle, attr_handle = data
        if attr_handle == rx_handle:
            try:
                incoming = ble.gatts_read(rx_handle)
                print("Mac -> ESP32:", incoming.decode())
            except Exception as e:
                print("Error reading:", e)

ble.irq(irq)

# Advertising with device name
adv_data = b"\x02\x01\x06" + bytes([len(DEVICE_NAME)+1, 0x09]) + DEVICE_NAME.encode()
ble.gap_advertise(100_000, adv_data)
print(f"BLE active, advertising as '{DEVICE_NAME}'...")


def send_to_server(msg):
    ble.gatts_write(tx_handle, msg)
    for conn_handle in connections:
        try:
            ble.gatts_notify(conn_handle, tx_handle)
        except Exception as e:
            print(f"Notify error: {e}")