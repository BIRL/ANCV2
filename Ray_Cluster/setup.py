import subprocess
import socket
import sys


HEAD_NODE_IP = "192.168.1.10"
RAY_PORT = "6381"
#WORKER_NODE_IPS = ["10.115.78.18", "10.115.78.22", "10.115.78.32"]
WORKER_NODE_IPS = ["192.168.1.12", "192.168.1.14", "192.168.1.15"]
USERNAME = "umer_sultan"
DIRECTORY = "/home/umer_sultan/repos/ANC-Pipeline"
VENV_PATH = f"{DIRECTORY}/venv/bin/activate"


def setup_ray_cluster():
    try:
        hostname = socket.gethostname()

        # Stop any existing ray cluster and clean up
        print(f"[{hostname}@{HEAD_NODE_IP}] -> Stopping any existing Ray cluster...")
        subprocess.run(f"bash -c 'source {VENV_PATH} && ray stop'", shell=True, check=True)

        # Clean up Ray temp files on head node
        print(f"[{hostname}@{HEAD_NODE_IP}] -> Cleaning up Ray temp files...")
        subprocess.run("rm -rf /tmp/ray/*", shell=True, check=True)

        # Start ray cluster with activated venv
        print(f"[{hostname}@{HEAD_NODE_IP}] -> Starting Ray cluster...")
        subprocess.run(
            f"bash -c 'source {VENV_PATH} && ray start --head --port={RAY_PORT} --dashboard-host=0.0.0.0 --disable-usage-stats'",
            shell=True, check=True
        )

        #ssh into the worker nodes for each node
        for ip in WORKER_NODE_IPS:
            try:
                hostname = socket.gethostname()
                print(f"[{hostname}@{ip}] -> Connecting to worker node...")
                
                # First cd, then source the venv with full path
                command = f"cd {DIRECTORY} && bash -c 'source {VENV_PATH} && ray stop && rm -rf /tmp/ray/* && ray start --address={HEAD_NODE_IP}:{RAY_PORT} --disable-usage-stats && ray status'"
                
                subprocess.run(["ssh", f"{USERNAME}@{ip}", command], check=True)
                print(f"[{hostname}@{ip}] -> Worker node setup complete")
            except subprocess.CalledProcessError as e:
                print(f"Error setting up worker node {ip}: {str(e)}")
                continue

        #ray started successfully
        print(f"[{hostname}@{HEAD_NODE_IP}] -> Ray cluster started successfully!")

        #ray status
        print(f"[{hostname}@{HEAD_NODE_IP}] -> Checking Ray status...")
        subprocess.run(f"bash -c 'source {VENV_PATH} && ray status'", shell=True, check=True)

    except subprocess.CalledProcessError as e:
        print(f"Command failed with error: {str(e)}")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error occurred: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    setup_ray_cluster()


# Ulimits before ray start: gitlab-ci-scripts/ray/raise-ulimits.sh (used by start-head.sh / start-worker.sh)