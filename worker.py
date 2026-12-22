from workers import wsgi
from evently.wsgi import application
Default = wsgi.entrypoint(application)
