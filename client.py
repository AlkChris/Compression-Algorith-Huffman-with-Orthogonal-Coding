#Από τους: Χριστοδούλου Αλκιβιάδης
# Ο αλγοριθμος συμπίεσης και ο κωδικας που χρησιμοποιήθηκε είναι ο Huffman/ Ορθογώνιος κώδικας
#Η διαδικτυακή εφαρμογή υλοποιήθηκε με RESTful interface

import requests
import mimetypes
from PIL import Image
from collections import Counter
import heapq
import numpy as np
import matplotlib.pyplot as plt
import random
import hashlib
import base64
import math



filename = input("Enter an image: ")
mime_type, encoding = mimetypes.guess_type(filename)


#Node class
class Node: 
   def __init__(self, value, frequency):
      self.value = value
      self.frequency = frequency
      self.left = None
      self.right = None

   def __lt__(self, other):  #this is used in order to make it clear how to compare two Node objects based on their frequency (for heapq.heapify(heap) to work)
        return self.frequency < other.frequency

#Finding the frequency of each pixel
def get_pixel_frequencies(image_path):   
    img = Image.open(image_path).convert('L')  # Convert to grayscale
    pixels = list(img.getdata())
    frequency = Counter(pixels)
    return frequency


#Traversing the tree formed starting from the root
#Maintaining an auxiliary array (codes). While moving to the left child, write 0 to the array. While moving to the right child, write 1 to the array
#Printing the array when a leaf node is encountered

def codeAssign(root, codes, curr):
   if root is None:
	   return
  
   #Any leaf node represents a character
   if root.left is None and root.right is None:
      codes[root.value] = curr
      #codes.append(curr)
      return 
	
   codeAssign(root.left, codes, curr + '0')
   codeAssign(root.right, codes, curr + '1')


#Checking if the input is the required type
if mime_type == 'image/jpeg' or mime_type == 'image/jpg' or mime_type == 'image/png' :
  print("The type of input is valid: " + mime_type)
  
  frequencies_list = get_pixel_frequencies(filename)
  
  print(frequencies_list)

  #Making the Min Heap for the Nodes (initially null)
  heap = []
  heapq.heapify(heap)

  #Making 256 nodes (number of unique pixel number) and inserting nodes
  for key, value in frequencies_list.items():
     node = Node(key, value)
     heapq.heappush(heap, node)


  print(len(heap)) #Printing the length of the heap

  while(len(heap) >= 2):
     
     #Extracting two minimum frequency nodes from min heap

     #Left Node
     left = heapq.heappop(heap) #removes and returns the smallest element from a min-heap

     #Right node 
     right = heapq.heappop(heap) # again it is used to remove and return the smallest element from a min-heap

     #Adding a new internal node with frequency that is the sum of the two minimum frequencies 
     newNode = Node(None ,left.frequency + right.frequency) 
     newNode.left = left  
     newNode.right = right

     heapq.heappush(heap, newNode)

  root = heapq.heappop(heap)
  codes = {}
  codeAssign(root, codes, "")
  #After calling codeAssign the codes will be a dictionary with keys the pixel values and values the codes assigned to each node (pixel)
  #Each string is the binary code representing the path from the root to a leaf

  for pixel_value, code in codes.items():  #printing the huffman codes
    print(f"Pixel Value: {pixel_value}, Code: {code}")

  #calculating the hash of the bitstream !with the errors
  def sha256(data):
      return hashlib.sha256(data.encode('utf-8')).hexdigest()

  # image 
  def compressingPhoto(codes, image_path):
    #convert the image to grayscale stored as a 2d array making it easier to handle and compress the data
    img = Image.open(image_path).convert('L') 
    pixels = list(img.getdata())
    bitstream = []
    for pixel in pixels:
      if pixel in codes:
        bitstream.append(codes[pixel])
      else:
        print("No code for pixel value:" + str(pixel))
    compressed_str = ''.join(bitstream)
    
    hash = sha256(compressed_str)
 
    #adding padding to make it a multiple of 8(a full byte) 
    mod = len(compressed_str)%8
    numOfZeros = 8 - mod  
    compressed_str += '0'*numOfZeros
    
    #converting it to a byte array
    byte_array = bytearray()
    for i in range (0, len(compressed_str), 8):
      temp_str = ''
      for j in range (i, i+8):
        temp_str += compressed_str[j]
      byte_array.append(int(temp_str, 2))
      
    #adding padding according to the PKCS#7 signature 
    padding = 16 - (len(byte_array)%16)
    if padding == 0:
      padding = 16
    
    for k in range (0, padding):
      byte_array.append(padding)
      
    
    return byte_array, numOfZeros, hash

  array_byte, zeros, hash = compressingPhoto(codes, filename)

  temp_byte_array = []
  for i in range(len(array_byte)):
      temp_byte_array.append(format(int(array_byte[i]), '08b'))

  #orthogonal_code
  def orthogonal_coding(byte_array):
      encoded_list = []
    
      for i in range(0,len(byte_array), 16):   
        bits = []
        temp = ''
        for j in range(i, i + 16):
            bits.append(byte_array[j])
        #creating a 16x8 matrix
        matrix = [list(row) for row in bits]
        for k in range(16):
            sums = 0
            for l in range(8):
                sums += int(matrix[k][l]) 
                temp += matrix[k][l]
            #adding the parity bits of each row
            temp += str(sums % 2)
        for l in range(8):
            sums = 0
            for k in range(16):
                sums += int(matrix[k][l])
            #adding the parity bits of each row
            temp += str(sums % 2)
        encoded_list.append(temp)
      return encoded_list
 
  bit_list= orthogonal_coding(temp_byte_array)

  bitstream2 = ''
  for k in bit_list:
     bitstream2 += k
  
  #calculating entropy
  def entropy(bitstream):
      p0 = bitstream.count('0') / len(bitstream)
      p1 = bitstream.count('1') / len(bitstream)
      ent = 0
      ent -= p0 * math.log2(p0) + p1 * math.log2(p1)
      
      return ent
   
  ent = entropy(bitstream2) 

  #inserting random errors to X% of the length of the bitstream, where X is given by the user
  def errors(bitstream, X):
    bitstream = list(bitstream)
    print(len(bitstream))
    num_error = int(len(bitstream) * (X/100))  
    temp = random.sample(range(len(bitstream)), num_error)
    for i in temp:
        if bitstream[i] == '1':
           bitstream[i] = '0'
        else:
           bitstream[i] = '1'
    bitstream = ''.join(bitstream)
    return bitstream, num_error

  X = float(input("Enter the length of the error:"))
  bitstream2, number_error = errors(bitstream2, X)

  #encoding it using Base64
  def base64_conv(bitstream):
     byte_array = bytearray()
     for i in range (0, len(bitstream), 8):
       temp_str = ''
       for j in range (i, i+8):
         temp_str += bitstream[j]
       byte_array.append(int(temp_str, 2))
     return base64.b64encode(byte_array).decode('utf-8')

  base = base64_conv(bitstream2)
  	
  print ('File Type: ' + mime_type)  

  #the local ip address and the port of the server
  url = 'http://192.168.1.63:5000/message'

  #the json message that will be send to the server
  data = {
          "encoded_message": base,
          "compression_algorithm": "huffman",
          "encoding": "orthogonal",
          "parameters": {
                         "dict" : codes, 
                         "pad" : zeros,
                        },
          "errors": number_error,
          "SHA256": hash,
          "entropy": ent,
         }

  response = requests.post(url, json=data)

  print("Response from Laptop A:", response.json())

else: print("This is not an image: " + mime_type)

