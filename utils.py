import configparser
from datetime import datetime
import pandas as pd
import cv2
import re


# This function reads the config.ini file and returns the config property.
def get_config_property(property_name):
    config = configparser.ConfigParser()
    config.read('config.ini')
    return str(config['ExtractionSettings'][property_name])


# Generate output file name with timestamp
def generate_output_filename(extension):
    # Get the filename
    output_file = get_config_property('output_file')
    # Get the current date and time
    now = datetime.now()
    # Format the date and time
    timestamp = now.strftime('%Y-%m-%d_%H-%M-%S')
    # Combine the prefix, timestamp, and extension
    filename = f'{output_file}_{timestamp}.{extension}'
    return filename


# this function is to check if it is null or empty of pandas
def check_null_empty_nan(value):
    # Null check
    if pd.isnull(value):
        return True
    # NA check
    if pd.isna(value):
        return True
    return False


# This function is to draw the bounding boxes that contain the target text in the image
def drawBoundingBoxes(imagePath, pytesseract, is_match, full_match_pattern, partial_match_pattern, target_text):
    img = cv2.imread(imagePath)
    # Convert the image from BGR to RGB
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    # Use pytesseract to extract the text from the image
    data = pytesseract.image_to_data(img, lang='eng', output_type=pytesseract.Output.DATAFRAME)
    # Filter the data to get only the rows with valid data
    valid_data = data[data.conf > 0]
    grouped_lines = valid_data.groupby(['block_num', 'line_num'])
    for name, group in grouped_lines:
        #Below commented for testing
        # line_text = ' '.join(group.text)
        line_text = ' '.join(str(t) for t in group.text if pd.notnull(t))
        x_min = group.left.min()
        y_min = group.top.min()
        x_max = group.left.max() + group.width.max()
        y_max = group.top.max() + group.height.max()
        
        
        
        if is_match == 1 and re.search(full_match_pattern, line_text):
            cv2.rectangle(img, (x_min, y_min), (x_max, y_max), (0, 0, 255), 1)
            cv2.putText(img, target_text, (x_min, y_min - 5), cv2.FONT_HERSHEY_SIMPLEX,
                        0.5, (50, 50, 255), 1)
            cv2.imwrite(imagePath, img)
        elif is_match == 0.5 and re.search(partial_match_pattern, line_text):
            cv2.rectangle(img, (x_min, y_min), (x_max, y_max), (0, 0, 255), 1)
            cv2.putText(img, target_text, (x_min, y_min - 5), cv2.FONT_HERSHEY_SIMPLEX,
                        0.5, (50, 50, 255), 1)
            cv2.imwrite(imagePath, img)
        
