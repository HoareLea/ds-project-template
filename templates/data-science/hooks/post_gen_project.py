import os
import shutil

include_agent_scaffolding = "{{cookiecutter.include_agent_scaffolding}}"
include_streamlit_app = "{{cookiecutter.include_streamlit_app}}"
include_fastapi_app = "{{cookiecutter.include_fastapi_app}}"
include_reference_examples = "{{cookiecutter.include_reference_examples}}"

proj_path = os.getcwd()

# Remove agent scaffolding if not selected
if include_agent_scaffolding.lower() not in ['yes', 'y']:
    os.remove(os.path.join(proj_path, 'AGENTS.md'))
    os.remove(os.path.join(proj_path, 'CONTEXT.md'))
    shutil.rmtree(os.path.join(proj_path, 'docs', 'adr'))
    shutil.rmtree(os.path.join(proj_path, 'tasks'))

# Remove unnecessary app templates
if include_streamlit_app.lower() not in ['yes', 'y']:
    shutil.rmtree(os.path.join(proj_path, 'app_streamlit'))
    shutil.rmtree(os.path.join(proj_path, 'assets'))
    shutil.rmtree(os.path.join(proj_path, '.streamlit'))

if include_fastapi_app.lower() not in ['yes', 'y']:
    shutil.rmtree(os.path.join(proj_path, 'app_fastapi'))

if include_reference_examples.lower() not in ['yes', 'y']:
    shutil.rmtree(os.path.join(proj_path, 'examples'))
