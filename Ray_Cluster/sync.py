from setup import DIRECTORY, WORKER_NODE_IPS, USERNAME, HEAD_NODE_IP
import subprocess



BRANCH = "dev"
install_dependencies = False



def sync_ray_cluster():
    # Check if current node is head node, then just pull the latest changes
    if HEAD_NODE_IP == subprocess.check_output("hostname -I", shell=True).decode().strip():
        command = f"cd {DIRECTORY} && git fetch && git checkout {BRANCH} && git pull"
        subprocess.run(command, shell=True, check=True)
    else:
        command = f"cd {DIRECTORY} && git fetch && git checkout {BRANCH} && git pull"
        subprocess.run(["ssh", f"{USERNAME}@{HEAD_NODE_IP}", command], check=True)

    #visit all worker nodes with ssh
    for ip in WORKER_NODE_IPS:
        print(f"[{USERNAME}@{ip}] -> Syncing Ray cluster on branch {BRANCH}...")
        
        # Combine cd and git commands in a single shell command
        command = f"cd {DIRECTORY}"
        command += " && git fetch && git checkout " + BRANCH + " && git pull"
        if install_dependencies:
            command += " && source venv/bin/activate"
            command += " && pip install -r requirements.txt"
        subprocess.run(["ssh", f"{USERNAME}@{ip}", command], check=True)

        print(f"[{USERNAME}@{ip}] -> Ray cluster synced")
    
if __name__ == "__main__":
    sync_ray_cluster()