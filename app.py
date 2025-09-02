from flask import Flask, request, jsonify, send_file, render_template
from kubernetes import client, config
import tempfile

app = Flask(__name__, template_folder="templates")

# Load kubeconfig (from ~/.kube/config or in-cluster)
try:
    config.load_kube_config()  # Works for local/dev with ~/.kube/config
except:
    try:
        config.load_incluster_config()  # Works inside Kubernetes pod
    except:
        raise RuntimeError("❌ No valid kubeconfig found. Either mount ~/.kube/config or run inside a Kubernetes cluster.")


apps_v1 = client.AppsV1Api()
core_v1 = client.CoreV1Api()

# Serve frontend
@app.route("/")
def home():
    return render_template("index.html")

# Get all namespaces
@app.route("/namespaces", methods=["GET"])
def list_namespaces():
    namespaces = core_v1.list_namespace()
    return jsonify([ns.metadata.name for ns in namespaces.items])

# Get deployments in namespace
@app.route("/deployments", methods=["GET"])
def list_deployments():
    ns = request.args.get("namespace")
    deployments = apps_v1.list_namespaced_deployment(ns)
    return jsonify([d.metadata.name for d in deployments.items])

# Restart deployment
@app.route("/deployments/restart", methods=["POST"])
def restart_deployment():
    data = request.json
    ns = data["namespace"]
    name = data["name"]

    patch = {
        "spec": {
            "template": {
                "metadata": {
                    "annotations": {
                        "kubectl.kubernetes.io/restartedAt": str(client.rest.datetime.datetime.utcnow())
                    }
                }
            }
        }
    }
    apps_v1.patch_namespaced_deployment(name, ns, patch)
    return jsonify({"message": f"Deployment {name} restarted in {ns}"}), 200

# Get pods in namespace
@app.route("/pods", methods=["GET"])
def list_pods():
    ns = request.args.get("namespace")
    pods = core_v1.list_namespaced_pod(ns)
    return jsonify([p.metadata.name for p in pods.items])

# Download pod logs
@app.route("/pods/<pod>/logs", methods=["GET"])
def download_logs(pod):
    ns = request.args.get("namespace")
    logs = core_v1.read_namespaced_pod_log(name=pod, namespace=ns)

    # Save to temp file
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".txt")
    tmp.write(logs.encode("utf-8"))
    tmp.close()
    return send_file(tmp.name, as_attachment=True, download_name=f"{pod}.txt")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

