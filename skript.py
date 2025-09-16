#!/usr/bin/env python3
"""
Простой Mininet-WiFi сценарий:
- создаёт одну точку доступа (ap1) и одну станцию (sta1)
- запускает iperf UDP поток между sta1 и ap1
- через некоторое время применяет tc netem на интерфейсе sta1-wlan0
  чтобы ввести потери/задержки (имитация помех)
Требования: python3, Mininet-WiFi (mn_wifi), iperf (или iperf3).
"""

from time import sleep
from mn_wifi.net import Mininet_wifi
from mn_wifi.node import OVSKernelAP
from mn_wifi.cli import CLI
from mn_wifi.log import setLogLevel, info

def topology():
    net = Mininet_wifi(accessPoint=OVSKernelAP)
    info("*** Adding nodes\n")
    ap1 = net.addAccessPoint('ap1', ssid='testSSID', mode='g', channel='1')
    sta1 = net.addStation('sta1', ip='10.0.0.1/8')
    h1 = net.addHost('h1', ip='10.0.0.2/8')  # сервер для iperf

    net.configureWifiNodes()

    info("*** Starting network\n")
    net.build()
    ap1.start([])

    info("*** Setting up iperf server on h1 and client on sta1\n")
    # Запускаем iperf (UDP) сервер на h1
    h1.cmd('iperf -s -u -i 1 >/tmp/iperf_server.log 2>&1 &')
    # Короткая пауза для старта
    sleep(1)
    # Запускаем iperf клиент с длительностью 60s на sta1
    # (отправляет трафик на h1)
    info("*** Starting iperf traffic (UDP) from sta1 to h1\n")
    sta1.cmd('iperf -c 10.0.0.2 -u -t 60 -b 5M >/tmp/iperf_client.log 2>&1 &')

    # Дадим 10 секунд "нормального" трафика
    sleep(10)

    info("*** Introducing artificial 'interference' via tc netem: 80% packet loss for 20s\n")
    # На интерфейсе sta1 это обычно sta1-wlan0; проверим фактическое имя можно через ifconfig в Mininet CLI
    # Здесь используем sta1-wlan0 как наиболее распространённый вариант
    iface = 'sta1-wlan0'
    # Добавляем 80% потерь и 200ms задержки
    sta1.cmd(f'tc qdisc add dev {iface} root netem loss 80% delay 200ms')
    # Подождём 20 секунд с введёнными потерями
    sleep(20)

    info("*** Removing netem rules (restoring normal conditions)\n")
    sta1.cmd(f'tc qdisc del dev {iface} root netem')

    info("*** Let traffic finish\n")
    sleep(30)

    info("*** Stopping network\n")
    net.stop()

if __name__ == '__main__':
    setLogLevel('info')
    topology()
