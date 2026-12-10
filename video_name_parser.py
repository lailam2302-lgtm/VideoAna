# Description: This script contains a function to parse the video names and extract the student ID and student name
import re

# ------ AW 2024.10.27 files named to StudentName.<extension>
import os

#def parse_video_names(video_names):
#    # Ensure video_names is a list even if a single string is passed
#    if isinstance(video_names, str):
#        video_names = [video_names]

    # Regex pattern to match the student ID and the student name, considering any or no file extension
# ------ AW 2024.10.27 files named to StudentName.<extension>
#    pattern =  r"([^@]+)@.*?_attempt_\d{4}-\d{2}-\d{2}-\d{2}-\d{2}-\d{2}_(.*?)(\.\w+)?$"
#    pattern =  r"([^@]+)@.*?_attempt_\d{4}-\d{2}-\d{2}-\d{2}-\d{2}-\d{2}(.*?)(\.\w+)?$"
#    parsed_videos = []

#    for video_name in video_names:

# ------ AW 2024.10.27 files named to StudentName.<extension>
#         student_name, file_ext = os.path.splitext(video_name)
#         student_id = "18000000s"
#         parsed_videos.append((student_id, student_name))

# ------ AW 2024.10.27 files named to StudentName.<extension>
#        match = re.match(pattern, video_name)
#        if match:
#            student_id = match.group(1)
#            student_name = match.group(2)
#            parsed_videos.append((student_id, student_name))
#        else:
#            print("No match found for:", video_name)
# ------ Philip 2025-03-05 
'''
def parse_video_names(video_names):
    # Ensure video_names is a list even if a single string is passed
    if isinstance(video_names, str):
        video_names = [video_names]

    # Regex pattern to match the student name and ID after "Student " and before the attempt section
    # MP4 File named Example: IA 1 _10__ Student Chan Lai Lam 陳豊霖 _22017957S_common.cpce-polyu.edu.hk__attempt_20240228204755_Chan Lai Lam
    # pattern = r'.*Student (.+?) _(\d{8}s)_.*'
    #pattern = r'.*Student (.+?) \((\d{8}s)@.*'
    pattern = r'[ _]([A-Za-z ]+)\s*\((\d{8}[aAsS])\)'
    parsed_videos = []

    for video_name in video_names:
        match = re.match(pattern, video_name)
        if match:
            student_name = match.group(1)
            student_id = match.group(2)
            parsed_videos.append((student_id, student_name))
        else:
            print(f"No match found for: {video_name}")
    return parsed_videos
'''
'''
def parse_video_names(video_names):
    if isinstance(video_names, str):
        video_names = [video_names]

    # Allow chinese, english, underscore, and space
    pattern = r'^([^_]+)_attempt_'
    parsed_videos = []

    for video_name in video_names:
        match = re.match(pattern, video_name)  
        if match:
            student_name = match.group(1).strip()
            student_id = "23002301S"
            #student_id = match.group(2).strip()
            parsed_videos.append((student_id, student_name))
        else:
            print(f"No match found for: {video_name}")
    
    return parsed_videos

'''
def parse_video_names(video_names):
    # Ensure video_names is a list even if a single string is passed
    if isinstance(video_names, str):
        video_names = [video_names]

    # Regex pattern to match the desired format <student name>_attempt_<student ID>.mp4
    pattern = r'^(.*?)_attempt_(\d{8}[AaSs])\.mp4$'  # Adjusting the pattern to capture both fields
    parsed_videos = []

    for video_name in video_names:
        match = re.match(pattern, video_name)  
        if match:
            student_name = match.group(1).strip()  # Capture student name
            student_id = match.group(2).strip()     # Capture student ID
            parsed_videos.append((student_id, student_name))
        else:
            print(f"No match found for: {video_name}")
    
    return parsed_videos