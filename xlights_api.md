/api/playlists/stop 	Immediately stop the currently running playlist

/api/playlist/Default/start Start the playlist named Default

/api/fppd/status Gets the current status of the FPPD daemon
Output:
{
  "MQTT": {
    "configured": true,
    "connected": true
  },
  "bridging": false,
  "current_playlist": {
    "count": "1",
    "description": "Idle 30 seconds",
    "index": "1",
    "playlist": "Idle30",
    "type": "pause"
  },
  "current_sequence": "",
  "current_song": "",
  "dateStr": "Sat Feb 26",
  "fppd": "running",
  "mode": 2,
  "mode_name": "player",
  "multisync": false,
  "next_playlist": {
    "playlist": "Idle30",
    "start_time": "Sun Feb 27 @ 12:00 AM - (Everyday)"
  },
  "repeat_mode": 1,
  "scheduler": {
    "currentPlaylist": {
      "actualEndTime": 1645938000,
      "actualEndTimeStr": "Sun Feb 27 @ 12:00 AM",
      "actualStartTime": 1645911479,
      "actualStartTimeStr": "Sat Feb 26 @ 04:37 PM",
      "currentTime": 1645911483,
      "currentTimeStr": "Wed Dec 31 @ 07:00 PM",
      "playlistName": "Idle30",
      "scheduledEndTime": 1645938000,
      "scheduledEndTimeStr": "Sun Feb 27 @ 12:00 AM",
      "scheduledStartTime": 1645851600,
      "scheduledStartTimeStr": "Sat Feb 26 @ 12:00 AM",
      "secondsRemaining": 26517,
      "stopType": 0,
      "stopTypeStr": "Graceful"
    },
    "enabled": 1,
    "nextPlaylist": {
      "playlistName": "Idle30",
      "scheduledStartTime": 0,
      "scheduledStartTimeStr": "Sun Feb 27 @ 12:00 AM - (Everyday)"
    },
    "status": "playing"
  },
  "seconds_elapsed": "5",
  "seconds_played": "5",
  "seconds_remaining": "25",
  "status": 1,
  "status_name": "playing",
  "time": "Sat Feb 26 16:38:03 EST 2022",
  "timeStr": "04:38 PM",
  "timeStrFull": "04:38:03 PM",
  "time_elapsed": "00:05",
  "time_remaining": "00:25",
  "uptime": "00:04",
  "uptimeDays": 0.000046296296296296294,
  "uptimeHours": 0.0011111111111111111,
  "uptimeMinutes": 0.06666666666666667,
  "uptimeSeconds": 4,
  "uptimeStr": "0 days, 0 hours, 0 minutes, 4 seconds",
  "uptimeTotalSeconds": 4,
  "uuid": "M2-4c928e82-f67f-930d-56ee-7f883e62591b",
  "volume": 70
}


/api/system/status Gives a fppd, network, current playlist, schedule, utilization, host, version, and mqtt information. Can also pass an optional array of ip addresses like &ip[]=192.168.0.1&ip[]=192.168.0.2 to get information on a remote. It can also provide temperature readings
output
{ "MQTT": { "configured": false, "connected": false }, "branch": "v8.5", "bridging": false, "current_playlist": { "count": "0", "description": "", "index": "0", "playlist": "", "type": "" }, "current_sequence": "", "current_song": "", "dateStr": "Fri Aug 15", "fppd": "running", "host_description": "FPP", "host_name": "planet", "mode": 2, "mode_name": "player", "multisync": false, "next_playlist": { "playlist": "Default", "start_time": "Sat Aug 16 @ 12:00 AM - (Everyday)" }, "platform": "BeagleBone Black", "powerBad": false, "repeat_mode": "0", "scheduler": { "enabled": 1, "nextPlaylist": { "playlistName": "Default", "scheduledStartTime": 1755327600, "scheduledStartTimeStr": "Sat Aug 16 @ 12:00 AM - (Everyday)" }, "status": "idle" }, "seconds_played": "0", "seconds_remaining": "0", "sensors": [ { "formatted": "51.5", "label": "Temp1: ", "postfix": "", "prefix": "", "value": 51.5, "valueType": "Temperature" }, { "formatted": "38.0", "label": "Temp2: ", "postfix": "", "prefix": "", "value": 38.024658203125, "valueType": "Temperature" }, { "formatted": "12.5V", "label": "VIN1: ", "postfix": "V", "prefix": "", "value": 12.53232421875, "valueType": "Voltage" }, { "formatted": "12.5V", "label": "VIN2: ", "postfix": "V", "prefix": "", "value": 12.513867187499999, "valueType": "Voltage" }, { "formatted": "12.5V", "label": "VIN3: ", "postfix": "V", "prefix": "", "value": 12.53232421875, "valueType": "Voltage" }, { "formatted": "12.5V", "label": "VIN4: ", "postfix": "V", "prefix": "", "value": 12.526171875, "valueType": "Voltage" } ], "status": 0, "status_name": "idle", "time": "Fri Aug 15 23:06:25 PDT 2025", "timeStr": "11:06 PM", "timeStrFull": "11:06:25 PM", "time_elapsed": "00:00", "time_remaining": "00:00", "uptime": "42:05", "uptimeDays": 0.02922453703703704, "uptimeHours": 0.7013888888888888, "uptimeMinutes": 42.083333333333336, "uptimeSeconds": 5, "uptimeStr": "0 days, 0 hours, 42 minutes, 5 seconds", "uptimeTotalSeconds": 2525, "uuid": "M1-2312SBB01386", "version": "8.5.1", "volume": 70, "wifi": [], "interfaces": [ { "ifindex": 2, "ifname": "eth0", "flags": [ "BROADCAST", "MULTICAST", "UP", "LOWER_UP" ], "mtu": 1500, "qdisc": "mq", "operstate": "UP", "group": "default", "txqlen": 1000, "link_type": "ether", "address": "64:8c:bb:7c:c1:41", "broadcast": "ff:ff:ff:ff:ff:ff", "addr_info": [ { "family": "inet", "local": "192.168.8.135", "prefixlen": 24, "broadcast": "192.168.8.255", "scope": "global", "label": "eth0", "valid_life_time": 4294967295, "preferred_life_time": 4294967295 } ], "config": { "INTERFACE": "eth0", "PROTO": "static", "ADDRESS": "192.168.8.135", "NETMASK": "255.255.255.0", "GATEWAY": "192.168.8.1" } } ], "rebootFlag": 0, "restartFlag": 0, "advancedView": { "HostName": "planet", "HostDescription": "", "Platform": "BeagleBone Black", "Variant": "BeagleBone Black", "SubPlatform": "TI AM335x BeagleBone Black", "backgroundColor": "", "Mode": "player", "Logo": "beagle_black.png", "Version": "8.5.1", "Branch": "v8.5", "multisync": false, "OSVersion": "v2025-02", "OSRelease": "Debian GNU/Linux 12 (bookworm)", "channelRanges": "0-18965", "majorVersion": 8, "minorVersion": 5, "typeId": 65, "uuid": "M1-2312SBB01386", "capeInfo": { "name": "K16A-B", "id": "K16A-B", "version": "3.0" }, "Utilization": { "CPU": 12.195121951219505, "Memory": 28.83361017704493, "Uptime": "0:43", "Disk": { "Media": { "Free": 24925405184, "Total": 31344373760 }, "Root": { "Free": 24925405184, "Total": 31344373760 } } }, "Kernel": "6.11.0-fpp7", "LocalGitVersion": "3c40b2e", "RemoteGitVersion": "e104428", "UpgradeSource": "github.com", "IPs": [ "192.168.8.135" ] } }


/api/channel/output/processors
GET Returns the current configuration of any output processors.
Output:
{
  "outputProcessors": [
    {
      "type": "Brightness",
      "active": 0,
      "description": "",
      "start": 1,
      "count": 10,
      "brightness": 50,
      "gamma": 1
    },
    {
      "type": "Brightness",
      "active": 0,
      "description": "",
      "start": 100,
      "count": 2,
      "brightness": 24,
      "gamma": 1
    }
  ],
  "status": "OK"
}

POST 	Overwrites the output Processor settings file with a new configuration and returns back the file after the save
Input:
{
  "outputProcessors": [
    {
      "type": "Brightness",
      "active": 0,
      "description": "",
      "start": 1,
      "count": 10,
      "brightness": 50,
      "gamma": 1
    },
    {
      "type": "Brightness",
      "active": 0,
      "description": "",
      "start": 100,
      "count": 2,
      "brightness": 24,
      "gamma": 1
    }
  ]
}
Output:
{
  "outputProcessors": [
    {
      "type": "Brightness",
      "active": 0,
      "description": "",
      "start": 1,
      "count": 10,
      "brightness": 50,
      "gamma": 1
    },
    {
      "type": "Brightness",
      "active": 0,
      "description": "",
      "start": 100,
      "count": 2,
      "brightness": 24,
      "gamma": 1
    }
  ],
  "status": "OK"
}

/api/system/fppd/restart Restarts the fppd process. Can also pass ?quick=1 to reload some configuration without full restart