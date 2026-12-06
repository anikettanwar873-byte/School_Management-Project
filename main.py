from pathlib import Path;
from abc import ABC, abstractmethod;
import json;
database = "School_data.json"
data = {"Students": [], "Teachers": []} #dummy database 
if Path(database).exists():
    with open(database, "r") as f:
        content = f.read()
        if content: #agr content var main kuch hoga to usko load kar do
            data = json.loads(content)
def save():
    with open(database,"w") as f:
        json.dump(data,f,indent=4)

class Persons(ABC):
    @abstractmethod
    def get_roles(self):
        pass
    @abstractmethod
    def register(self):
        pass
    # @abstractmethod
    # def show_details(self):
    #     pass
    @staticmethod
    def valid_email(email):
        if '@' in email and '.' in email:
            return True
        else:
            return False
class Student(Persons):
    def get_roles(self):
        return "Student"
    def register(self):
        name = input("Enter your name: ")
        age = int(input("Enter your age: "))
        email = input("Enter your email: ")
        roll_no = input("Enter your roll number: ")
        if not Persons.valid_email(email):
            print("Invalid email")
            return
        #check if roll number already exists
        for i in data['Students']:
            if i['roll_no'] == roll_no:
                print("Roll number already exists")
                return
        data['Students'].append({"name":name,"age": age,"email":email,"roll_no":roll_no,"grades":{}})
        save()
        print(f"Student {name} registered")
    def add_grade(self):
        roll_no = input("Enter student roll number: ")
        subject = input("Enter subject: ")
        marks = float(input("Enter marks: "))
        for i in data['Students']:
            if i['roll_no'] == roll_no:
                i['grades'][subject] = marks
                save()
                print(f"Grade added for student {i['name']}")
                return
            print("Student not found")
    def showdetails(self):
        roll_no = input("Enter student roll number: ")
        for i in data['Students']:
            if i['roll_no'] == roll_no:
                grades = i['grades']
                avg = sum(grades.values())/len(grades) if grades else 0
                print(f"Name: {i['name']}")
                print(f"Age: {i['age']}")
                print(f"Email: {i['email']}")
                print(f"Roll Number: {i['roll_no']}")
                print(f"Grades: {i['grades']}")
                print(f"Average Marks: {avg}")
                return
        print("Student not found")

stud = Student()
class Teacher(Persons):
    def get_roles(self):
        return "Teacher"
    def register(self):
            name = input("Enter your name: ")
            age = int(input("Enter your age: "))
            email = input("Enter your email: ")
            subj = input("Enter your subject: ")
            emp_id = input("Enter your employee ID: ")
            if not Persons.valid_email(email):
                print("Invalid email")
                return
            #check if employee ID already exists
            for i in data['Teachers']:
                if i['emp_id'] == emp_id:
                    print("Employee ID already exists")
                    return
            data['Teachers'].append({"name":name,"age": age,"email":email,"emp_id":emp_id,"subject": subj})
            save()
            print(f"Teacher {name} registered")
    def showdetails(self):
        emp_id = input("Enter employee ID: ")
        for i in data['Teachers']:
            if i['emp_id'] == emp_id:
                print(f"Name: {i['name']}")
                print(f"Age: {i['age']}")
                print(f"Email: {i['email']}")
                print(f"Employee ID: {i['emp_id']}")
                print(f"Subjects: {i['subjects']}")
                return
        print("Teacher not found")
teach = Teacher()
print("Press 1 for student Registration: ")
print("Press 2 for teachers Registration: ")
print("Press 3 to add grades:  ")
print("Press 4 to show a student details: ")
print("Press 5 to show a teachers details: ")
choice = int(input("Enter your choice: "))
if choice == 1:
    stud.register()
elif choice == 2:
    teach.register()
elif choice == 3:
    stud.add_grade()
elif choice == 4:
    stud.showdetails()
elif choice == 5:
    teach.showdetails()



