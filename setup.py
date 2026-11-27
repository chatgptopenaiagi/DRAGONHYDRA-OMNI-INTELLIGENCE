from pathlib import Path
from shutil import copytree
from setuptools import setup
from setuptools.command.build_py import build_py


class BuildWithPlayground(build_py):
    def run(self):
        super().run()
        copytree(Path(__file__).parent/"docs"/"playground",Path(self.build_lib)/"dragonhydra"/"playground",dirs_exist_ok=True)


setup(cmdclass={"build_py":BuildWithPlayground})

