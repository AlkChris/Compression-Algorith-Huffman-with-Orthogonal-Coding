#Από τους: Χριστοδούλου Αλκιβιάδης Π23199

from flask import Flask, request, jsonify
from PIL import Image
from collections import Counter
import heapq
import numpy as np
import matplotlib.pyplot as plt
import random
import hashlib
import base64
import math

app = Flask(__name__)


#decode base64
def decode_base64(message_base64):
  return base64.b64decode(message_base64)

#creation of hash
def hashing(decoded):
  temp_byte_array = []
  for i in range(len(decoded)):
      temp_byte_array.append(format(int(decoded[i]), '08b'))

  bitstream = ''
  for k in temp_byte_array:
      bitstream += k
  return hashlib.sha256(bitstream.encode('utf-8')).hexdigest()


#decoding, error detection and correction
def orthogonal_decoding_and_correction(decoded):
  temp_decoded = []
  for i in range(len(decoded)):
      temp_decoded.append(format(int(decoded[i]), '08b'))
  bitstream = ''
  for k in temp_decoded:
      bitstream += k
  bit_list = list(bitstream)
 
  decoded_list = []
  k = 0
  total_errors = 0  

  for i in range(0,len(bit_list), 152):
      bits = []
      temp = '' 
      matrix = []      

      #make a list containing 152bits
      for j in range(17):
          if j != 16:
             row = bit_list[k : k+9]
             k += 9
          else: 
             row = bit_list[k : k+8]
             k += 8
          #creation of a 17x9 matrix 
          matrix.append(row)

      detected_errors_row = []
      detected_errors_col = []
 
      #detecting errors on rows
      for j in range(16):
          sum = 0
          for l in range(8):
              sum += int(matrix[j][l])
          if (sum % 2) != int(matrix[j][8]):
              detected_errors_row.append(j)

      #detecting errors on columns
      for l in range(8):
          sum = 0
          for j in range(16):
              sum += int(matrix[j][l])
          if (sum % 2) != int(matrix[16][l]):
              detected_errors_col.append(l)
      

      #error tracking and correction
      #in orthogonal code we can only correct 1bit errors inside each block of bits
      #if there are are 2bits corrupted we can detect them but not always pin point the exact location of them 
      #while anymore become undetectable. 
      if not(len(detected_errors_col) == 0 and len(detected_errors_row) == 0):      
         if len(detected_errors_col) == 1 and len(detected_errors_row) == 1:
            if matrix[detected_errors_row[0]][detected_errors_col[0]] == '1':
                matrix[detected_errors_row[0]][detected_errors_col[0]] = '0'
                total_errors += 1
            else: 
                matrix[detected_errors_row[0]][detected_errors_col[0]] = '1'
         elif (len(detected_errors_col) != 0 and len(detected_errors_row) == 0) or (len(detected_errors_col) == 0 and len(detected_errors_row) != 0):
                print("possible error on the parity bit")
                total_errors += len(detected_errors_col) + len(detected_errors_row)
         else:
               print("Too many errors in one block to detect")
      
      for j in range(16):
          for l in range(8):
              temp += matrix[j][l]
      decoded_list.append(temp) 
  return decoded_list, total_errors


def remove_and_rebuild(array_byte, zeros):
  # remove the padding
  temp = array_byte[-1]
  temp2 = len(array_byte)-1
  for i in range(temp):
      array_byte.pop(temp2-i)

  #rebuild the bitstream
  temp_byte_array = []
  for i in range(len(array_byte)):
      temp_byte_array.append(format(int(array_byte[i]), '08b'))

  bitstream = ''
  for k in temp_byte_array:
      bitstream += k
  
  #remove the zeros that were added to previously in order to make the bitstream a multiple of 8
  bitstream = bitstream[:-zeros]
  return bitstream


#decompression of huffman's algorithm
def decompression(dictionary, bitstream):
  #reversing the dictionary that was used to compress the message 
  dict = {v: k for k, v in dictionary.items()}

  decompressed_output = []
  temp = ''

  for bit in bitstream:
      temp += bit
      if temp in dict:
          decompressed_output.append(dict[temp])
          temp = ''
  return decompressed_output

#calculation of entropy after the correction of errors
def entropy(bitstream):
    p0 = bitstream.count('0') / len(bitstream)
    p1 = bitstream.count('1') / len(bitstream)
    ent = 0
    ent -= p0 * math.log2(p0) + p1 * math.log2(p1)
    
    return ent

@app.route('/message', methods=['POST'])
def received_message():
    data = request.json
    base64_message = data['encoded_message']
    param = data['parameters']
    diction = param['dict']
    padding = param['pad']
    errors = data['errors']
    hash = data['SHA256']
    encoding = data['encoding']
    compression = data['compression_algorithm']
    entro = data['entropy']

    decoded_message = decode_base64(base64_message)
    
    bit_list, errors_detected = orthogonal_decoding_and_correction(decoded_message)
    
    bitstream = ''
    for k in bit_list:
       bitstream += k

    byte_array = bytearray()
    for i in range (0, len(bitstream), 8):
       temp_str = ''
       for j in range (i, i+8):
         temp_str += bitstream[j]
       if len(temp_str) == 8:
          byte_array.append(int(temp_str, 2))
   
    bitstream = remove_and_rebuild(byte_array, padding)
    
    decompressed = decompression(diction, bitstream)
    
    temp_byte_array = []
    for i in range(len(decompressed)):
        temp_byte_array.append(format(int(decompressed[i]), '08b'))

    bitstream = ''
    for k in temp_byte_array:
       bitstream += k
    sha = hashing(decoded_message)

    ent = entropy(bitstream)
   
    if sha == hash:
       print("The hashes match!")
       print("Hash: " + sha)
    else:
       print("The hashes are not the same")  

    print("The hash that was made after the decompression of the message and the correction of as many as possible errors is: " + sha)
    print("While the hash of the original message is: " + hash) 

    print("The entropy of the final message after the decompression and the correction of errors is: " + str(ent))
    print("While the entropy of the message before the insertion of errors is: " + str(entro))

    print("Compression algorithm used: " + compression)
    print("Encoding that was used: " + encoding)
    print("Errors that we detected: " + str(errors_detected) + ". Actuall amount of errors: " + str(errors))
    
    return jsonify({"status": "success"})

@app.route('/')
def home():
    return "Server API is running"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)


