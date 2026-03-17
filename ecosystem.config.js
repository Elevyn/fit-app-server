module.exports = {
  apps: [
    {
      name: "api-python",
      script: "./pulse/bin/gunicorn",
      args: "-w 4 -b 0.0.0.0:5005 appgpt:app",
      interpreter: "/usr/bin/python3",  // Especificar Python en lugar de Node.js
      env: {
        PYTHONUNBUFFERED: "1"
      }
    }
  ]
};

