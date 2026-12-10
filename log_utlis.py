import logging

# Generate timestamp for the log file
from datetime import datetime
timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')

# Set up the log file and the logging level and format
logging.basicConfig(filename=f"./logs/Log-{timestamp}.txt",level=logging.INFO, format='%(asctime)s:%(levelname)s:%(message)s',
                    filemode='w')
# Create a logger object to write log messages
logger = logging.getLogger()


# Create a function to write log messages
def textLog(msg):
    logger.info(msg)
    print(msg)

