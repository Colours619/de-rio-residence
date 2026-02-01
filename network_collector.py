"""
GIX Network Data Collector - Collects metrics from network devices
File: network_collector.py
"""
import asyncio
import json
import logging
from typing import Dict, List, Any
import aiohttp
import async_timeout
from datetime import datetime, timezone
from influxdb_client import InfluxDBClient
from influxdb_client.client.write_api import SYNCHRONOUS
import config

class NetworkDataCollector:
    """Collects network metrics from GIX infrastructure"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.influx_client = InfluxDBClient(
            url=config.INFLUXDB_URL,
            token=config.INFLUXDB_TOKEN,
            org=config.INFLUXDB_ORG
        )
        self.write_api = self.influx_client.write_api(write_options=SYNCHRONOUS)
        
        # Network devices to monitor
        self.devices = [
            {"name": "core-switch-01", "ip": "10.0.1.1", "type": "switch"},
            {"name": "border-router-01", "ip": "10.0.1.2", "type": "router"},
            {"name": "bgp-route-server", "ip": "10.0.1.3", "type": "server"},
            # Add more devices as needed
        ]
    
    async def collect_device_metrics(self, device: Dict) -> Dict[str, Any]:
        """Collect SNMP metrics from a network device"""
        try:
            metrics = {
                "measurement": "device_metrics",
                "tags": {
                    "device_name": device["name"],
                    "device_type": device["type"],
                    "device_ip": device["ip"],
                    "location": "gix-accra"
                },
                "fields": {},
                "time": datetime.now(timezone.utc)
            }
            
            # Simulate collecting metrics (in production, use pysnmp or similar)
            # CPU utilization
            metrics["fields"]["cpu_utilization"] = self._simulate_cpu_usage()
            
            # Memory usage
            metrics["fields"]["memory_used_percent"] = self._simulate_memory_usage()
            
            # Interface statistics (simplified)
            metrics["fields"]["interface_up_count"] = 48
            metrics["fields"]["total_traffic_gbps"] = self._simulate_traffic()
            
            # BGP session status (if applicable)
            if device["type"] == "router":
                metrics["fields"]["bgp_sessions_up"] = 35
                metrics["fields"]["bgp_sessions_total"] = 40
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error collecting metrics from {device['name']}: {e}")
            return None
    
    async def collect_netflow_data(self) -> List[Dict]:
        """Collect and process NetFlow/sFlow data"""
        netflow_records = []
        
        try:
            # In production, this would connect to NetFlow collectors
            # For demonstration, simulate some traffic patterns
            
            # Simulate traffic between major ISPs in Ghana
            isp_traffic = [
                {"src_as": 30986, "dst_as": 30844, "bytes": 4500000000, "packets": 30000000},
                {"src_as": 30844, "dst_as": 30986, "bytes": 3800000000, "packets": 25000000},
                {"src_as": 37153, "dst_as": 30986, "bytes": 2200000000, "packets": 15000000},
            ]
            
            for traffic in isp_traffic:
                record = {
                    "measurement": "netflow_traffic",
                    "tags": {
                        "source_as": f"AS{traffic['src_as']}",
                        "destination_as": f"AS{traffic['dst_as']}",
                        "traffic_type": "local_peering"
                    },
                    "fields": {
                        "bytes": traffic["bytes"],
                        "packets": traffic["packets"],
                        "bytes_per_second": traffic["bytes"] / 300  # 5-minute interval
                    },
                    "time": datetime.now(timezone.utc)
                }
                netflow_records.append(record)
                
        except Exception as e:
            self.logger.error(f"Error collecting NetFlow data: {e}")
            
        return netflow_records
    
    def write_to_influxdb(self, metrics: List[Dict]):
        """Write collected metrics to InfluxDB"""
        try:
            self.write_api.write(
                bucket=config.INFLUXDB_BUCKET,
                record=metrics
            )
            self.logger.info(f"Successfully wrote {len(metrics)} metrics to InfluxDB")
        except Exception as e:
            self.logger.error(f"Error writing to InfluxDB: {e}")
    
    async def run_collection_cycle(self):
        """Main collection cycle - runs every 30 seconds"""
        self.logger.info("Starting network data collection cycle")
        
        all_metrics = []
        
        # Collect from all devices concurrently
        tasks = [self.collect_device_metrics(device) for device in self.devices]
        device_results = await asyncio.gather(*tasks)
        
        # Filter out None results and add to metrics list
        for result in device_results:
            if result:
                all_metrics.append(result)
        
        # Collect NetFlow data
        netflow_data = await self.collect_netflow_data()
        all_metrics.extend(netflow_data)
        
        # Write to database
        if all_metrics:
            self.write_to_influxdb(all_metrics)
        
        self.logger.info(f"Collection cycle complete. Collected {len(all_metrics)} metrics")
    
    # Helper simulation methods (replace with real collection in production)
    def _simulate_cpu_usage(self) -> float:
        import random
        return random.uniform(15.0, 65.0)
    
    def _simulate_memory_usage(self) -> float:
        import random
        return random.uniform(40.0, 85.0)
    
    def _simulate_traffic(self) -> float:
        import random
        return random.uniform(25.0, 45.0)  # Gbps

async def main():
    """Main entry point for the collector service"""
    collector = NetworkDataCollector()
    
    # Run collection every 30 seconds
    while True:
        await collector.run_collection_cycle()
        await asyncio.sleep(30)

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    asyncio.run(main())