# Light weight python for image base
FROM python:3.11-slim

# Create a working directory
WORKDIR /app

# Install dependencies from requirements file
COPY requirements.txt .

# Run pip install command inside container to install all our libraries
RUN pip install --no-cache-dir -r requirements.txt

#Copy all project files 
COPY . . 

# Run the script when container starts

CMD ["python", "wiki_slack.py"]