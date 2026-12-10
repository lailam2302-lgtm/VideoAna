# This program enables teachers to implement active learning (AL) by helping them to grade student-created screencasts (SCSs). 
# The program uses computer vision to extract important keywords from the SCSs based on the teacher's requirements. 
# The teacher defines his/her requirements in a simple text file. The program reports its findings in a log file in text format.
#
# The program was developed by Dr. Adam Wong at PolyU SPEED with the assistance from research assistant Mr. Kia Tsang.

# Adam 2024 Feb - Show only the first occurrence of a target
# Adam 2024 Oct - Read source_videos_path from config file

#### ===== IMPORT PACKAGES =====
#### s
import os, sys
import pytesseract
from target_criteria import TargetCriteria
import urllib.parse
import pandas as pd
import csv
import openpyxl
from doc_utilities import write_students_to_doc
from student import Target

from log_utlis import textLog

from process_videos import process_videos

from utils import generate_output_filename, get_config_property

#xlsx_utilities/////////////////////////////

from utils import check_null_empty_nan


# Function to write a list of Student objects to a CSV file, including dynamic columns from keywords
def write_students_to_csv(students, filename):
    # Create the directory if it doesn't exist
    directory = os.path.dirname(filename)
    os.makedirs(directory, exist_ok=True)
    # Open the file in write mode
    with open(filename, mode='w', newline='', encoding='utf-8-sig') as file:
        writer = csv.writer(file)
        # Write the header row
        headers = ['Student ID', 'Student Name', 'Concept', 'Rubrics group', 'Target Text', 'Match', 'Marks(Full)', 'Time(mm:ss) & Link',
                   'Suggested Comments']
        writer.writerow(headers)

        # Write student data
        for student in students:
            for target in student.targets:
                if target.timestamp != -1:
                    video_url = 'file://' + urllib.parse.quote(student.video_path)
                    video_url += '#t=' + str(target.timestamp)
                    # Convert the timestamp to mm:ss format
                    minutes, seconds = divmod(target.timestamp, 60)
                    timestamp_str = '{:02}:{:02}'.format(int(minutes), int(seconds))
                    timestamp_link = timestamp_str
                else:
                    timestamp_link = 'X'

                marks_full = str(target.calculate_score()) + ' (' + str(target.full_score) + ')'
                row = [student.student_id, student.student_name, target.concept, target.rubrics_group, target.target_text,
                       target.match_result, marks_full, timestamp_link, target.comments]
                writer.writerow(row)


# Create a function to read the data from the xlsx file
def read_xlsx_to_array(filename):
    # Create an array to store the data from the xlsx file
    list = []
    target_texts = [] #Keep track of target texts for ordering

    # Open the xlsx file
    try:
        data = pd.read_excel(filename)
        # Loop through the rows in the xlsx file and append the data to the array
        for index, row in data.iterrows():
            concept = '' if check_null_empty_nan(row.iloc[0]) else row.iloc[0]
            rubrics_group = '' if check_null_empty_nan(row.iloc[1]) else row.iloc[1]
            target_text = '' if check_null_empty_nan(row.iloc[2]) else row.iloc[2]

            #Append to target texts for ordering
            target_texts.append(target_text)

            
            full_match_pattern = '' if check_null_empty_nan(row.iloc[3]) else row.iloc[3]
            partial_match_pattern = '' if check_null_empty_nan(row.iloc[4]) else row.iloc[4]
            is_regrex = False if check_null_empty_nan(row.iloc[5]) else True if str(row.iloc[5]).lower() == 'true' else False
            mark = 0 if check_null_empty_nan(row.iloc[6]) else int(row.iloc[6])
            comment_no_found = '' if check_null_empty_nan(row.iloc[7]) else row.iloc[7]
            comment_full_match = '' if check_null_empty_nan(row.iloc[8]) else row.iloc[8]
            comment_partial_match = '' if check_null_empty_nan(row.iloc[9]) else row.iloc[9]
            list.append(TargetCriteria(
                concept,
                rubrics_group,
                target_text,
                full_match_pattern,
                partial_match_pattern,
                is_regrex,
                mark,
                comment_no_found,
                comment_full_match,
                comment_partial_match,
            ))
    except Exception as e:
        print(f'Error reading xlsx file: {e}')
        return list, target_texts

    return list, target_texts

# Set the path to the Tesseract-OCR executable
pytesseract.pytesseract.tesseract_cmd = get_config_property('tesseract_path')

# Create a list to store the student objects
students = []

#### ===== THE MAIN PROGRAM =====
####
# Initials variables
filename = ''
try:
    textLog("Program started\n")
    # Create a directory for the target text
    targetOutputPath = './OutPut/'
    # Read the data from the specify file
    filename = get_config_property('keyword_file')
    # if the filename is not absolute, make it absolute
    if not os.path.isabs(filename):
        filename = os.path.abspath(filename)
    # the targetSets is the list of keywords objects
    targetSets, targetTexts = read_xlsx_to_array(filename)
    targetTexts = []

    for targetSet in targetSets:
        targetTexts.append(targetSet.target_text)

except:
    textLog(f"Target text file missing. Please define your target texts in a {filename} file.")
    sys.exit(0)

# Read the interval from the config file (in seconds)
userInterval = int(get_config_property('interval'))

# Create directory for the frames
if not os.path.exists(targetOutputPath):
    os.makedirs(targetOutputPath)

# Create video path
textLog("Capturing videos from the source video folder")

prevStudent = "dummy"

# Get the videos path of the source video folder
# source_videos_path = os.path.abspath('./St_Videos/')
source_videos_path = get_config_property('source_videos_path')

# Check if the source video folder is empty
# if yes, print a message and exit the program
if not os.listdir(source_videos_path):
    textLog("No video files found in the source video folder. Please add video files to the source video folder.")
    sys.exit(0)

# Process the videos
students = process_videos(source_videos_path,targetOutputPath,targetSets,userInterval)
# End of process videos

# Check if the student include all the keywords
# if not, add the missing keywords to the student object and set the match result to 0
for student in students:
    for text in targetTexts:
        # check if the target text is in the student's targets object
        if text not in [target.target_text for target in student.targets]:
            # if not, add a new target object to the student's targets object
            # get the subObject from targetSets which has the same target text
            subObject = [targetSet for targetSet in targetSets if targetSet.target_text == text][0]
            new_target = Target(concept=subObject.concept,
                                rubrics_group = subObject.rubrics_group, #Philip 20251030
                                target_text=subObject.target_text,
                                full_score=subObject.mark,
                                match_result=0,
                                timestamp=-1,
                                comments=subObject.comment_no_found)
            student.add_target(new_target)

# End of program message
textLog("OCR completed. Please check the respective target text folders.")

# Sort each student's targets based on the order in targetTexts
for student in students:
    student.targets.sort(key=lambda x: targetTexts.index(x.target_text) if x.target_text in targetTexts else len(targetTexts))

# Print the student objects
for student in students:
    print(str(student))
    print("\n")

# This function is to save the output to a file
# def save_output(students):
#     # get the output type from the config file
#     output_type = get_config_property('output_type')
#     # check if output to csv or doc
#     if output_type == 'csv':
#         # Write the result to a CSV file
#         write_students_to_csv(students, generate_output_filename('csv'))
#     elif output_type == 'docx':
#         # Write the result to a Word document
#         write_students_to_doc(students, generate_output_filename('docx'))

# Testing 5th August    
# This function is to save the output to a file
def save_output(students):
    # Get the output type from the config file
    output_type = get_config_property('output_type')
    
    # Prepare lists for all and found keywords
    all_rows = []
    found_rows = []
    for student in students:
        for target in student.targets:
            if isinstance(target.timestamp, str):
                timestamp_str = target.timestamp
            elif target.timestamp != -1:
                minutes, seconds = divmod(target.timestamp, 60)
                timestamp_str = '{:02}:{:02}'.format(int(minutes), int(seconds))
            else:
                timestamp_str = 'X'
    # for student in students:
    #     for target in student.targets:
    #         # Convert the timestamp to mm:ss format
    #         if target.timestamp != -1:
    #             minutes, seconds = divmod(target.timestamp, 60)
    #             timestamp_str = '{:02}:{:02}'.format(int(minutes), int(seconds))
    #         else:
    #             timestamp_str = 'X'
            # Prevent text wrapping in CSV
            clean_target_text = str(target.target_text).replace('\n', ' ').replace('\r', ' ')
            
            marks_full = str(target.calculate_score()) + ' (' + str(target.full_score) + ')'
            row = [student.student_id, student.student_name, target.concept, target.rubrics_group, clean_target_text,
                   target.match_result, marks_full, timestamp_str, target.comments]

            # Append to all_rows
            all_rows.append(row)

            # Append to found_rows if the keyword is found
            # if target.match_result > 0:  # Assuming > 0 means found
            #     found_rows.append(row)
            # Check if match_result is numeric and > 0, OR if it is a highlight ('X')
            if (isinstance(target.match_result, (int, float)) and target.match_result > 0) or str(target.match_result) == 'X':
                found_rows.append(row)

    # Write the results to CSV files
    if output_type == 'csv':
        # Name for the files
        base_filename = generate_output_filename('csv')
        all_filename = base_filename
        found_filename = all_filename.replace('.csv', '_keywords.csv')

        # Write all rows to the first CSV
        with open(all_filename, mode='w', newline='', encoding='utf-8-sig') as file:
            writer = csv.writer(file)
            headers = ['Student ID', 'Student Name', 'Concept', 'Rubrics group', 'Target Text', 'Match', 'Marks(Full)', 'Time(mm:ss)',
                       'Suggested Comments']
            writer.writerow(headers)
            writer.writerows(all_rows)

        # Write found rows to the second CSV
        with open(found_filename, mode='w', newline='', encoding='utf-8-sig') as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            writer.writerows(found_rows)
#End of Testing 5th August

# Autoword function was deleted

# Save the result to file
save_output(students)

# End of program message
textLog("Program ended\n")
