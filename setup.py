from distutils.core import setup
import py2exe

setup(
    name="Nombre ejecutable",
    version="1.0",
    description="Breve descripcion",
    author="autor",
    author_email="email del autor",
    url="C:\Users\tito2\OneDrive\Escritorio\Nueva carpeta",
    license="tipo de licencia",
    scripts=["iris.py"],
    console=["iris.py"],
    options={"py2exe": {"bundle_files": 1}},
    zipfile=None,
)